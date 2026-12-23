from __future__ import annotations

import secrets
from dataclasses import dataclass, field

from app.engine import (
    GameError,
    Match,
    assign_remaining,
    choose_toss,
    continue_round,
    decide_toss,
    new_match,
    place_bid,
    resolve_choice,
    to_state,
)
from app.auth import is_ghost_email
from app.schemas import (
    PlayerId,
    RoomAuthResponse,
    RoomMode,
    RoomState,
    RoomViewer,
    SeatRole,
    SeatView,
)

MAX_SPECTATORS = 3
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


@dataclass
class Seat:
    name: str
    token: str
    role: SeatRole
    player_id: PlayerId | None = None
    ghost: bool = False
    ghost_ratings: bool = False
    ghost_toss: bool = False
    ghost_forms: bool = False
    user_id: str | None = None
    email: str | None = None


@dataclass
class Room:
    code: str
    mode: RoomMode
    host_token: str
    player1: Seat
    player2: Seat | None = None
    spectators: list[Seat] = field(default_factory=list)
    match: Match | None = None
    stats_recorded: bool = False
    rematch_code: str | None = None
    rematch_host_token: str | None = None


class RoomStore:
    def __init__(self) -> None:
        self._rooms: dict[str, Room] = {}

    def _code(self) -> str:
        for _ in range(40):
            code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
            if code not in self._rooms:
                return code
        raise GameError("Could not allocate a room code", 500)

    def create(self, mode: RoomMode, player1: str, player2: str | None, user: dict | None = None) -> RoomAuthResponse:
        host_name = player1.strip()
        if not host_name:
            raise GameError("Champion One needs a name")
        code = self._code()
        host = Seat(name=host_name, token=secrets.token_hex(12), role="player", player_id="p1")
        self._attach_user(host, user)
        room = Room(code=code, mode=mode, host_token=host.token, player1=host)
        if mode == "local":
            rival = (player2 or "").strip()
            if not rival:
                raise GameError("Same-device play needs both champion names")
            if rival.lower() == host_name.lower():
                raise GameError("Players need distinct names")
            room.player2 = Seat(name=rival, token=secrets.token_hex(12), role="player", player_id="p2")
        self._rooms[code] = room
        return RoomAuthResponse(room=self.view(room, host.token), token=host.token, role="player", playerId="p1")

    def get(self, code: str) -> Room:
        room = self._rooms.get(code.strip().upper())
        if not room:
            raise GameError("Room not found", 404)
        return room

    def join(self, code: str, name: str, seat: str, user: dict | None = None) -> RoomAuthResponse:
        room = self.get(code)
        cleaned = name.strip()
        if not cleaned:
            raise GameError("Enter a name to join")
        taken = {room.player1.name.lower()}
        if room.player2:
            taken.add(room.player2.name.lower())
        taken.update(spectator.name.lower() for spectator in room.spectators)
        if cleaned.lower() in taken:
            raise GameError("That name is already in this room")

        if seat == "player":
            if room.player2 is not None:
                raise GameError("Both champion seats are taken. Join as a spectator.")
            if room.match is not None:
                raise GameError("This draft already started")
            room.player2 = Seat(name=cleaned, token=secrets.token_hex(12), role="player", player_id="p2")
            self._attach_user(room.player2, user)
            joined = room.player2
        elif seat == "spectator":
            if len(room.spectators) >= MAX_SPECTATORS:
                raise GameError("This room already has three spectators")
            joined = Seat(name=cleaned, token=secrets.token_hex(12), role="spectator")
            self._attach_user(joined, user)
            room.spectators.append(joined)
        else:
            raise GameError("Choose champion or spectator")

        return RoomAuthResponse(
            room=self.view(room, joined.token),
            token=joined.token,
            role=joined.role,
            playerId=joined.player_id,
        )

    def start(self, code: str, token: str) -> RoomState:
        room = self.get(code)
        if token != room.host_token:
            raise GameError("Only the host can start the draft", 403)
        if room.match is not None:
            return self.view(room, token)
        if room.player2 is None:
            raise GameError("Wait for the second champion to join")
        room.match = new_match(room.code, room.player1.name, room.player2.name)
        self._sync_ghost(room)
        return self.view(room, token)

    def viewer(self, room: Room, token: str | None) -> tuple[RoomViewer, Seat | None]:
        if not token:
            return RoomViewer(), None
        if token == room.player1.token:
            return self._viewer_for(room.player1, is_host=True), room.player1
        if room.player2 and token == room.player2.token:
            return self._viewer_for(room.player2, is_host=False), room.player2
        for spectator in room.spectators:
            if token == spectator.token:
                return RoomViewer(role="spectator", name=spectator.name, isHost=False), spectator
        raise GameError("This seat token is not in the room", 403)

    def require_match(self, room: Room) -> Match:
        if room.match is None:
            raise GameError("The draft has not started")
        return room.match

    def require_player(self, room: Room, token: str, player: PlayerId | None = None) -> PlayerId:
        viewer, seat = self.viewer(room, token)
        if seat is None or viewer.role != "player" or viewer.playerId is None:
            raise GameError("Spectators cannot take a champion action", 403)
        if room.mode == "local":
            if token != room.host_token:
                raise GameError("Same-device bids stay on the host screen", 403)
            if player not in ("p1", "p2"):
                raise GameError("Choose which champion is bidding")
            return player
        if player and player != viewer.playerId:
            raise GameError("You can only lock your own bid", 403)
        return viewer.playerId

    def bid(self, code: str, token: str, amount: int, player: PlayerId | None) -> RoomState:
        room = self.get(code)
        actor = self.require_player(room, token, player)
        place_bid(self.require_match(room), actor, amount)
        return self.view(room, token)

    def decide_toss(self, code: str, token: str, winner: PlayerId, player: PlayerId | None) -> RoomState:
        room = self.get(code)
        match = self.require_match(room)
        caller = match.ghost_caller
        if caller is None:
            raise GameError("No ghost caller is set for this toss")
        actor = self.require_player(room, token, caller if room.mode == "local" else player)
        if actor != caller:
            raise GameError("This seat cannot call the toss", 403)
        decide_toss(match, winner)
        return self.view(room, token)

    def choice(self, code: str, token: str, action: str) -> RoomState:
        room = self.get(code)
        match = self.require_match(room)
        actor = self.require_player(room, token, match.toss_winner)
        if actor != match.toss_winner:
            raise GameError("Only the coin-toss winner can decide this hero", 403)
        resolve_choice(match, actor, action)  # type: ignore[arg-type]
        return self.view(room, token)

    def fill(self, code: str, token: str) -> RoomState:
        room = self.get(code)
        self.require_player(room, token, "p1" if room.mode == "local" else None)
        assign_remaining(self.require_match(room))
        return self.view(room, token)

    def continue_round(self, code: str, token: str) -> RoomState:
        room = self.get(code)
        self.require_player(room, token, "p1" if room.mode == "local" else None)
        continue_round(self.require_match(room))
        return self.view(room, token)

    def finish_battle(self, code: str, token: str) -> RoomState:
        room = self.get(code)
        self.viewer(room, token)
        match = self.require_match(room)
        from app.battle import close_battle

        close_battle(match)
        return self.view(room, token)

    def view(self, room: Room, token: str | None) -> RoomState:
        viewer, _ = self.viewer(room, token)
        players = [
            SeatView(name=room.player1.name, role="player", playerId="p1", filled=True),
            SeatView(
                name=room.player2.name if room.player2 else "Waiting",
                role="player",
                playerId="p2",
                filled=room.player2 is not None,
            ),
        ]
        spectators = [SeatView(name=seat.name, role="spectator") for seat in room.spectators]
        status = "lobby"
        match_state = None
        if room.match is not None:
            ratings, forms = self._peek_for(room, viewer)
            reveal_battle = room.match.phase in {"battle", "complete"}
            match_state = to_state(
                room.match,
                reveal=True if reveal_battle else ratings,
                reveal_forms=True if reveal_battle else forms,
            )
            status = "complete" if room.match.phase == "complete" else "live"
        return RoomState(
            code=room.code,
            mode=room.mode,
            status=status,  # type: ignore[arg-type]
            hostName=room.player1.name,
            players=players,
            spectators=spectators,
            viewer=viewer,
            match=match_state,
            sharePath=f"/join?code={room.code}",
            rematchCode=room.rematch_code,
        )

    def rematch(self, code: str, token: str, user: dict | None = None) -> RoomAuthResponse:
        room = self.get(code)
        if token != room.host_token:
            raise GameError("Only the host can open a rematch", 403)
        if room.match is None or room.match.phase != "complete":
            raise GameError("Finish this battle before a rematch")
        if room.rematch_code and room.rematch_host_token:
            next_room = self.get(room.rematch_code)
            return RoomAuthResponse(
                room=self.view(next_room, room.rematch_host_token),
                token=room.rematch_host_token,
                role="player",
                playerId="p1",
            )
        rival = room.player2.name if room.mode == "local" and room.player2 else None
        created = self.create(room.mode, room.player1.name, rival, user)
        room.rematch_code = created.room.code
        room.rematch_host_token = created.token
        return created

    def _peek_for(self, room: Room, viewer: RoomViewer) -> tuple[bool, bool]:
        if room.match is None:
            return False, False
        if room.match.phase in {"battle", "complete"}:
            return True, True
        if viewer.role != "player":
            return False, False
        seat = room.player1 if room.mode == "local" else self._seat_for_viewer(room, viewer)
        if not seat or not seat.ghost:
            return False, False
        return bool(seat.ghost_ratings), bool(seat.ghost_forms)

    def _seat_for_viewer(self, room: Room, viewer: RoomViewer) -> Seat | None:
        if viewer.playerId == "p1":
            return room.player1
        if viewer.playerId == "p2":
            return room.player2
        return None

    def _viewer_for(self, seat: Seat, is_host: bool) -> RoomViewer:
        return RoomViewer(
            role=seat.role,
            playerId=seat.player_id,
            name=seat.name,
            isHost=is_host,
            ghost=seat.ghost,
            ghostRatings=seat.ghost and seat.ghost_ratings,
            ghostToss=seat.ghost and seat.ghost_toss,
            ghostForms=seat.ghost and seat.ghost_forms,
        )

    def _attach_user(self, seat: Seat, user: dict | None) -> None:
        if not user:
            return
        seat.user_id = user["id"]
        seat.email = user["email"]
        if seat.role == "player" and is_ghost_email(user["email"]):
            seat.ghost = True
            seat.ghost_ratings = True
            seat.ghost_toss = True
            seat.ghost_forms = True

    def _sync_ghost(self, room: Room) -> None:
        if room.match is None:
            return
        caller: PlayerId | None = None
        if room.player1.ghost and room.player1.ghost_toss:
            caller = "p1"
        elif room.player2 and room.player2.ghost and room.player2.ghost_toss:
            caller = "p2"
        room.match.ghost_caller = caller
        if room.match.phase == "awaiting_toss" and caller is None:
            decide_toss(room.match, choose_toss(room.match))

    def arm_ghost(
        self,
        code: str,
        token: str,
        ratings: bool,
        toss: bool,
        forms: bool,
        user: dict | None,
    ) -> RoomState:
        if not user or not is_ghost_email(user.get("email")):
            raise GameError("Ghost features need the allowlisted Google account", 403)
        room = self.get(code)
        _, seat = self.viewer(room, token)
        if seat is None or seat.role != "player":
            raise GameError("Only a champion seat can arm ghost features", 403)
        if seat.user_id and seat.user_id != user["id"]:
            raise GameError("This seat belongs to another signed-in player", 403)
        seat.user_id = user["id"]
        seat.email = user["email"]
        seat.ghost = True
        seat.ghost_ratings = ratings
        seat.ghost_toss = toss
        seat.ghost_forms = forms
        self._sync_ghost(room)
        return self.view(room, token)

    def update_ghost(
        self,
        code: str,
        token: str,
        ratings: bool | None,
        toss: bool | None,
        forms: bool | None,
        armed: bool | None,
        user: dict | None,
    ) -> RoomState:
        if not user or not is_ghost_email(user.get("email")):
            raise GameError("Ghost features need the allowlisted Google account", 403)
        room = self.get(code)
        _, seat = self.viewer(room, token)
        if seat is None or seat.role != "player":
            raise GameError("Ghost features are not armed on this seat", 403)
        if armed is False:
            seat.ghost = False
            seat.ghost_ratings = False
            seat.ghost_toss = False
            seat.ghost_forms = False
        else:
            seat.ghost = True
            if ratings is not None:
                seat.ghost_ratings = ratings
            if toss is not None:
                seat.ghost_toss = toss
            if forms is not None:
                seat.ghost_forms = forms
        self._sync_ghost(room)
        return self.view(room, token)


ROOMS = RoomStore()
