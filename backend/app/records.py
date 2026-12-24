from __future__ import annotations

from app.rooms import Room
from app.schemas import VerdictResponse
from app.store import claim_match_record, consider_hall_feat, record_history, record_result


def record_room_result(room: Room, verdict: VerdictResponse) -> None:
    if room.match is None or room.stats_recorded:
        return
    match_id = f"{room.code}:{room.match.id}"
    if not claim_match_record(match_id):
        room.stats_recorded = True
        return

    seats = [("p1", room.player1)]
    if room.player2:
        seats.append(("p2", room.player2))

    recorded_users: set[str] = set()
    for player_id, seat in seats:
        if not seat.user_id or seat.user_id in recorded_users:
            continue
        if room.mode == "local" and player_id != "p1":
            continue
        if room.mode == "computer" and player_id != "p1":
            continue
        if verdict.draw:
            outcome = "draw"
        elif verdict.winner == player_id:
            outcome = "win"
        else:
            outcome = "loss"
        rival_id = "p2" if player_id == "p1" else "p1"
        rival_seat = room.player2 if rival_id == "p2" else room.player1
        ranked = room.mode != "computer"
        if ranked:
            record_result(
                seat.user_id,
                outcome,
                verdict.averages.get(player_id),
                both_win=verdict.bothWinner == player_id,
            )
        record_history(
            seat.user_id,
            match_id,
            rival_seat.name if rival_seat else "Rival",
            outcome,
            verdict.bothWinner == player_id,
            verdict.averages.get(player_id),
            room.mode,
            ranked,
        )
        recorded_users.add(seat.user_id)

    if room.mode != "computer":
        slots = [
            (player, slot)
            for player in verdict.players
            for slot in player.team
        ]
        if slots:
            expensive = max(slots, key=lambda item: (item[1].paid, item[1].character.power or 0))
            consider_hall_feat(
                "gods",
                expensive[0].name,
                expensive[1].character.form or expensive[1].character.name,
                expensive[1].paid,
                expensive[1].character.power or 0,
                match_id,
            )
            steals = [item for item in slots if item[1].paid == 0]
            if steals:
                steal = max(steals, key=lambda item: (item[1].character.power or 0, -item[1].paid))
                consider_hall_feat(
                    "shame",
                    steal[0].name,
                    steal[1].character.form or steal[1].character.name,
                    steal[1].paid,
                    steal[1].character.power or 0,
                    match_id,
                )

    room.stats_recorded = True
