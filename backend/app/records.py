from __future__ import annotations

from app.rooms import Room
from app.schemas import VerdictResponse
from app.store import mark_match_recorded, match_recorded, record_result


def record_room_result(room: Room, verdict: VerdictResponse) -> None:
    if room.match is None or room.stats_recorded:
        return
    match_id = f"{room.code}:{room.match.id}"
    if match_recorded(match_id):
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
        if verdict.draw:
            outcome = "draw"
        elif verdict.winner == player_id:
            outcome = "win"
        else:
            outcome = "loss"
        record_result(
            seat.user_id,
            outcome,
            verdict.averages.get(player_id),
            both_win=verdict.bothWinner == player_id,
        )
        recorded_users.add(seat.user_id)

    mark_match_recorded(match_id)
    room.stats_recorded = True
