from __future__ import annotations

from app.roles import role_for_hero
from app.rooms import Room
from app.roster import Character
from app.schemas import VerdictResponse
from app.store import (
    award_title,
    bump_skill,
    claim_match_record,
    consider_hall_feat,
    persist_hall,
    record_history,
    record_result,
    streak_for,
)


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
        team = []
        public_player = next((player for player in verdict.players if player.id == player_id), None)
        if public_player:
            team = [slot.character for slot in public_player.team]
        hall_role = dominant_role_from_public(team)
        record_history(
            seat.user_id,
            match_id,
            rival_seat.name if rival_seat else "Rival",
            outcome,
            verdict.bothWinner == player_id,
            verdict.averages.get(player_id),
            room.mode,
            ranked,
            hall_role=hall_role,
        )
        if ranked:
            for hero in team:
                bump_skill(seat.user_id, role_from_public(hero), outcome == "win")
            if outcome == "win":
                award_title(seat.user_id, "hall-victor", "Hall Victor")
                if verdict.bothWinner == player_id:
                    award_title(seat.user_id, "both-win-crown", "Both-Win Crown")
                streak, _last = streak_for(seat.user_id)
                if streak >= 3:
                    award_title(seat.user_id, "streak-keeper", "Streak Keeper")
                if hall_role:
                    award_title(seat.user_id, f"role-{hall_role.lower()}", f"{hall_role} Ace")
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
    persist_hall()


def role_from_public(hero) -> str:
    if getattr(hero, "role", None):
        return str(hero.role)
    fake = Character(
        id=hero.id,
        name=hero.baseName or hero.name,
        alias=hero.alias,
        continuity=hero.continuity,
        power=hero.power or 1,
        tier=hero.tier or "hero",
        abilities=list(hero.abilities or []),
        blurb=hero.blurb,
        imageUrl=hero.imageUrl,
    )
    return role_for_hero(fake)


def dominant_role_from_public(heroes) -> str | None:
    roles = [role_from_public(hero) for hero in heroes]
    if not roles:
        return None
    counts: dict[str, int] = {}
    for role in roles:
        counts[role] = counts.get(role, 0) + 1
    return max(counts, key=lambda role: (counts[role], role))
