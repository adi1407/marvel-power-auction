from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field

from app.pack import PACK_SIZE, draw_balanced_pack
from app.roster import Character
from app.schemas import (
    ChoiceAction,
    DraftedHero,
    MatchState,
    PlayerId,
    PublicPlayer,
    RoundReveal,
)

STARTING_CASH = 100
TEAM_CAP = 5
PLAYERS: tuple[PlayerId, PlayerId] = ("p1", "p2")


class GameError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class Player:
    id: PlayerId
    name: str
    cash: int = STARTING_CASH
    team: list[DraftedHero] = field(default_factory=list)


@dataclass
class Match:
    id: str
    players: dict[PlayerId, Player]
    pack: list[Character]
    index: int = 0
    phase: str = "bidding"
    bids: dict[PlayerId, int | None] = field(default_factory=lambda: {"p1": None, "p2": None})
    toss_winner: PlayerId | None = None
    toss_reason: str | None = None
    last_round: RoundReveal | None = None
    rng: random.Random = field(default_factory=random.Random)


class MatchStore:
    def __init__(self) -> None:
        self._matches: dict[str, Match] = {}

    def create(self, player1: str, player2: str) -> Match:
        match = Match(
            id=uuid.uuid4().hex[:10],
            players={
                "p1": Player(id="p1", name=player1.strip()),
                "p2": Player(id="p2", name=player2.strip()),
            },
            pack=draw_balanced_pack(),
        )
        self._matches[match.id] = match
        return match

    def get(self, match_id: str) -> Match:
        match = self._matches.get(match_id)
        if not match:
            raise GameError("Match not found", 404)
        return match


STORE = MatchStore()


def other(player: PlayerId) -> PlayerId:
    return "p2" if player == "p1" else "p1"


def current_hero(match: Match) -> Character | None:
    if match.phase == "complete" or match.index >= len(match.pack):
        return None
    return match.pack[match.index]


def public_players(match: Match) -> list[PublicPlayer]:
    result: list[PublicPlayer] = []
    for pid in PLAYERS:
        player = match.players[pid]
        result.append(
            PublicPlayer(
                id=pid,
                name=player.name,
                cash=player.cash,
                team=player.team,
                locked=match.bids[pid] is not None and match.phase == "bidding",
            )
        )
    return result


def to_state(match: Match) -> MatchState:
    return MatchState(
        id=match.id,
        phase=match.phase,  # type: ignore[arg-type]
        roundIndex=match.index,
        packSize=PACK_SIZE,
        teamCap=TEAM_CAP,
        currentHero=current_hero(match),
        players=public_players(match),
        lastRound=match.last_round,
        tossWinner=match.toss_winner,
        tossReason=match.toss_reason,
    )


def roster_full(match: Match, player: PlayerId) -> bool:
    return len(match.players[player].team) >= TEAM_CAP


def open_receiver(match: Match) -> PlayerId | None:
    open_players = [pid for pid in PLAYERS if not roster_full(match, pid)]
    if len(open_players) == 1:
        return open_players[0]
    return None


def _sync_phase(match: Match) -> None:
    if match.index >= PACK_SIZE:
        match.phase = "complete"
        return
    if any(roster_full(match, pid) for pid in PLAYERS):
        match.phase = "auto_fill"
    else:
        match.phase = "bidding"


def _award(match: Match, winner: PlayerId, hero: Character, paid: int, method: str) -> None:
    player = match.players[winner]
    if len(player.team) >= TEAM_CAP:
        raise GameError(f"{player.name} already has {TEAM_CAP} heroes")
    if paid > player.cash:
        raise GameError("Winner cannot afford the winning bid")
    player.cash -= paid
    player.team.append(DraftedHero(character=hero, paid=paid, method=method))


def _advance(match: Match) -> None:
    match.index += 1
    match.bids = {"p1": None, "p2": None}
    match.toss_winner = None
    match.toss_reason = None
    _sync_phase(match)


def place_bid(match: Match, player: PlayerId, amount: int) -> Match:
    if match.phase != "bidding":
        raise GameError("This round is not accepting bids")
    if player not in PLAYERS:
        raise GameError("Unknown player")
    if roster_full(match, "p1") or roster_full(match, "p2"):
        raise GameError("A roster is already full. Remaining heroes assign automatically.")
    cash = match.players[player].cash
    if amount < 0 or amount > 100:
        raise GameError("Bid must be between $0 and $100")
    if amount > cash:
        raise GameError(f"{match.players[player].name} only has ${cash} left")
    if match.bids[player] is not None:
        raise GameError("Bid already locked for this player")

    match.bids[player] = amount
    if match.bids["p1"] is None or match.bids["p2"] is None:
        return match

    hero = match.pack[match.index]
    bid1 = match.bids["p1"]
    bid2 = match.bids["p2"]
    assert bid1 is not None and bid2 is not None

    if bid1 == 0 and bid2 == 0:
        toss = match.rng.choice(PLAYERS)
        match.toss_winner = toss
        match.toss_reason = "both_pass"
        match.phase = "awaiting_choice"
        match.last_round = RoundReveal(
            hero=hero,
            bids={"p1": 0, "p2": 0},
            winner=None,
            method="both_pass",
            paid=0,
            tossWinner=toss,
        )
        return match

    if bid1 > bid2:
        winner: PlayerId = "p1"
        paid = bid1
        method = "high_bid"
        toss_winner = None
    elif bid2 > bid1:
        winner = "p2"
        paid = bid2
        method = "high_bid"
        toss_winner = None
    else:
        winner = match.rng.choice(PLAYERS)
        paid = bid1
        method = "tie_toss"
        toss_winner = winner

    _award(match, winner, hero, paid, method)
    match.last_round = RoundReveal(
        hero=hero,
        bids={"p1": bid1, "p2": bid2},
        winner=winner,
        method=method,
        paid=paid,
        tossWinner=toss_winner,
        assignedTo=winner,
    )
    _advance(match)
    return match


def resolve_choice(match: Match, player: PlayerId, action: ChoiceAction) -> Match:
    if match.phase != "awaiting_choice":
        raise GameError("No coin-toss choice is pending")
    if player != match.toss_winner:
        raise GameError("Only the coin-toss winner can decide this hero")
    hero = match.pack[match.index]
    receiver = player if action == "take" else other(player)
    if roster_full(match, receiver):
        raise GameError("That roster already has five heroes")
    method = "toss_take" if action == "take" else "toss_assign"
    _award(match, receiver, hero, 0, method)
    match.last_round = RoundReveal(
        hero=hero,
        bids={"p1": 0, "p2": 0},
        winner=receiver,
        method=method,
        paid=0,
        tossWinner=player,
        assignedTo=receiver,
    )
    _advance(match)
    return match


def autofill(match: Match) -> Match:
    if match.phase != "auto_fill":
        raise GameError("No automatic assignment is pending")
    receiver = open_receiver(match)
    if receiver is None:
        raise GameError("Both rosters still have room")
    hero = match.pack[match.index]
    _award(match, receiver, hero, 0, "roster_full")
    match.last_round = RoundReveal(
        hero=hero,
        bids={"p1": 0, "p2": 0},
        winner=receiver,
        method="roster_full",
        paid=0,
        assignedTo=receiver,
    )
    _advance(match)
    return match
