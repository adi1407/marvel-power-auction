from __future__ import annotations

import random

from app.engine import Match
from app.schemas import BattleClash, BattleFighter, BattleState, PlayerId

PLAYERS: tuple[PlayerId, PlayerId] = ("p1", "p2")
MAX_CLASHES = 400


def strike_damage(power: int, rng: random.Random) -> int:
    variance = rng.randint(-4, 4)
    return max(6, round(power * 0.38 + variance))


def _fighters(match: Match, player: PlayerId) -> list[BattleFighter]:
    fighters: list[BattleFighter] = []
    for slot in match.players[player].team:
        power = int(slot.hero.power or 0)
        fighters.append(
            BattleFighter(
                heroId=slot.hero.id,
                name=slot.hero.formName or slot.hero.name,
                maxHp=power,
                hp=power,
                fallen=power <= 0,
            )
        )
    return fighters


def _next_living(fighters: list[BattleFighter], start: int) -> int | None:
    for index in range(start, len(fighters)):
        if not fighters[index].fallen and fighters[index].hp > 0:
            return index
    return None


def _average(match: Match, player: PlayerId) -> float:
    team = match.players[player].team
    if not team:
        return 0.0
    return sum(int(slot.hero.power or 0) for slot in team) / len(team)


def simulate_battle(match: Match) -> BattleState:
    rng = random.Random(f"{match.id}:battle")
    sides = {player: _fighters(match, player) for player in PLAYERS}
    active = {player: _next_living(sides[player], 0) for player in PLAYERS}
    clashes: list[BattleClash] = []

    def snapshot_active(player: PlayerId) -> BattleFighter | None:
        index = active[player]
        if index is None:
            return None
        return sides[player][index]

    while active["p1"] is not None and active["p2"] is not None and len(clashes) < MAX_CLASHES:
        left = snapshot_active("p1")
        right = snapshot_active("p2")
        assert left is not None and right is not None
        p1_damage = strike_damage(left.maxHp, rng)
        p2_damage = strike_damage(right.maxHp, rng)
        p1_left = left.hp - p2_damage
        p2_left = right.hp - p1_damage
        left.hp = max(0, p1_left)
        right.hp = max(0, p2_left)
        p1_ko = left.hp <= 0
        p2_ko = right.hp <= 0
        if p1_ko:
            left.fallen = True
        if p2_ko:
            right.fallen = True
        p1_next = None
        p2_next = None
        if p1_ko:
            active["p1"] = _next_living(sides["p1"], (active["p1"] or 0) + 1)
            nxt = snapshot_active("p1")
            p1_next = nxt.heroId if nxt else None
        if p2_ko:
            active["p2"] = _next_living(sides["p2"], (active["p2"] or 0) + 1)
            nxt = snapshot_active("p2")
            p2_next = nxt.heroId if nxt else None
        clashes.append(
            BattleClash(
                index=len(clashes) + 1,
                p1HeroId=left.heroId,
                p2HeroId=right.heroId,
                p1Name=left.name,
                p2Name=right.name,
                p1Damage=p1_damage,
                p2Damage=p2_damage,
                p1Hp=left.hp,
                p2Hp=right.hp,
                p1Left=p1_left,
                p2Left=p2_left,
                p1Ko=p1_ko,
                p2Ko=p2_ko,
                p1NextId=p1_next,
                p2NextId=p2_next,
            )
        )

    p1_alive = [fighter for fighter in sides["p1"] if not fighter.fallen]
    p2_alive = [fighter for fighter in sides["p2"] if not fighter.fallen]
    winner: PlayerId | None = None
    draw = False
    if p1_alive and not p2_alive:
        winner = "p1"
    elif p2_alive and not p1_alive:
        winner = "p2"
    elif not p1_alive and not p2_alive:
        last = clashes[-1] if clashes else None
        p1_left = last.p1Left if last else 0
        p2_left = last.p2Left if last else 0
        if p1_left > p2_left:
            winner = "p1"
        elif p2_left > p1_left:
            winner = "p2"
        else:
            avg1 = _average(match, "p1")
            avg2 = _average(match, "p2")
            if avg1 > avg2:
                winner = "p1"
            elif avg2 > avg1:
                winner = "p2"
            else:
                draw = True
    else:
        avg1 = _average(match, "p1")
        avg2 = _average(match, "p2")
        if avg1 > avg2:
            winner = "p1"
        elif avg2 > avg1:
            winner = "p2"
        else:
            draw = True

    return BattleState(
        fighters={"p1": sides["p1"], "p2": sides["p2"]},
        clashes=clashes,
        winner=winner,
        draw=draw,
        p1Remaining=len(p1_alive),
        p2Remaining=len(p2_alive),
    )


def begin_battle(match: Match) -> Match:
    if match.battle is None:
        match.battle = simulate_battle(match)
    match.phase = "battle"
    return match


def close_battle(match: Match) -> Match:
    if match.phase == "complete":
        return match
    if match.phase != "battle":
        from app.engine import GameError

        raise GameError("The battle has not started")
    if match.battle is None:
        match.battle = simulate_battle(match)
    match.phase = "complete"
    return match
