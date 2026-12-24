from __future__ import annotations

from app.engine import Match
from app.schemas import DraftedHero, PlayerId, PublicCharacter, PublicPlayer, VerdictResponse


def _power(slot: DraftedHero) -> int:
    return slot.character.power or 0


def _label(hero: PublicCharacter) -> str:
    return hero.form or hero.name


def _average(team: list[DraftedHero]) -> float | None:
    if not team:
        return None
    return round(sum(_power(slot) for slot in team) / len(team), 1)


def _best_value(team: list[DraftedHero]) -> DraftedHero | None:
    if not team:
        return None
    return max(team, key=lambda slot: (_power(slot) / max(slot.paid, 1), _power(slot)))


def _overpay(team: list[DraftedHero]) -> DraftedHero | None:
    paid = [slot for slot in team if slot.paid >= 25]
    if not paid:
        return None
    return max(paid, key=lambda slot: slot.paid - _power(slot))


def _anchor(team: list[DraftedHero]) -> PublicCharacter | None:
    if not team:
        return None
    return max(team, key=_power).character


def _drag(team: list[DraftedHero]) -> PublicCharacter | None:
    if not team:
        return None
    return min(team, key=_power).character


def _other(player: PlayerId) -> PlayerId:
    return "p2" if player == "p1" else "p1"


def build_verdict(match: Match, public_players: list[PublicPlayer]) -> VerdictResponse:
    p1, p2 = public_players
    avg1 = _average(p1.team)
    avg2 = _average(p2.team)
    totals = {
        "p1": sum(_power(slot) for slot in p1.team),
        "p2": sum(_power(slot) for slot in p2.team),
    }

    battle = match.battle
    winner = None
    draw = False
    if match.forfeit_winner:
        winner = match.forfeit_winner
    elif battle is not None:
        winner = battle.winner
        draw = bool(battle.draw)
    elif not p1.team and not p2.team:
        draw = True
    elif not p1.team:
        winner = "p2"
    elif not p2.team:
        winner = "p1"
    elif avg1 is not None and avg2 is not None:
        if avg1 > avg2:
            winner = "p1"
        elif avg2 > avg1:
            winner = "p2"
        elif p1.cash > p2.cash:
            winner = "p1"
        elif p2.cash > p1.cash:
            winner = "p2"
        else:
            draw = True

    both_winner = None
    if winner and avg1 is not None and avg2 is not None:
        if winner == "p1" and avg1 > avg2:
            both_winner = "p1"
        elif winner == "p2" and avg2 > avg1:
            both_winner = "p2"

    reasons: list[str] = []
    if match.forfeit_winner:
        champ = p1 if winner == "p1" else p2
        rival = p2 if winner == "p1" else p1
        reasons.append(f"{rival.name} left the hall, so {champ.name} takes the match.")
    elif battle is not None:
        if draw:
            reasons.append("The last clash dropped both final heroes, and the hall could not split the field.")
        else:
            champ = p1 if winner == "p1" else p2
            rival = p2 if winner == "p1" else p1
            remaining = battle.p1Remaining if winner == "p1" else battle.p2Remaining
            if remaining:
                reasons.append(
                    f"{champ.name} won the battle with {remaining} hero{'es' if remaining != 1 else ''} still standing. "
                    f"{rival.name}'s five fighters all fell."
                )
            else:
                reasons.append(
                    f"The last clash dropped both final heroes. {champ.name} held more leftover health, so the hall awards the battle."
                )
            reasons.append(f"The fight ran {len(battle.clashes)} clashes. Power was health, and a fallen hero stayed out.")
        if both_winner:
            both_name = p1.name if both_winner == "p1" else p2.name
            reasons.append(f"{both_name} also held the higher draft average, so this counts as a both win.")
        elif winner:
            reasons.append("The battle decided the match. Draft average is recorded for rank, but it did not crown the winner.")

    if not match.forfeit_winner and (not p1.team or not p2.team):
        empty = p1.name if not p1.team else p2.name
        reasons.append(f"{empty} finished with no heroes, so the other roster takes the field by forfeit.")
    elif avg1 is not None and avg2 is not None:
        reasons.append(
            f"{p1.name} averaged {avg1:.1f} power across {len(p1.team)} heroes. "
            f"{p2.name} averaged {avg2:.1f} across {len(p2.team)}."
        )
        gap = abs(avg1 - avg2)
        if gap >= 12:
            reasons.append("The draft margin was dominant. One roster carried a higher class of power into the fight.")
        elif gap >= 5:
            reasons.append("One champion drafted a clearer average, then the battle settled the hall.")
        elif gap > 0:
            reasons.append("The draft averages were close. A single weaker pickup could have changed the both-win bonus.")
        else:
            reasons.append("The draft averages locked even, so only the battle could separate the champions.")

    for player in (p1, p2):
        anchor = _anchor(player.team)
        drag = _drag(player.team)
        value = _best_value(player.team)
        overpay = _overpay(player.team)
        if anchor:
            reasons.append(
                f"{player.name}'s anchor was {_label(anchor)} ({anchor.continuity}, power {anchor.power})."
            )
        if drag and anchor and drag.id != anchor.id:
            reasons.append(
                f"{player.name}'s drag was {_label(drag)} at power {drag.power}, which pulled the average down."
            )
        if value:
            reasons.append(
                f"Best value for {player.name}: {_label(value.character)} at ${value.paid} for power {value.character.power}."
            )
        if overpay and overpay.paid >= _power(overpay):
            reasons.append(
                f"{player.name} overpaid ${overpay.paid} for {_label(overpay.character)} (power {overpay.character.power})."
            )

    drafted = [slot.character for player in (p1, p2) for slot in player.team]
    comics = sum(1 for hero in drafted if hero.continuity == "Comics")
    mcu = sum(1 for hero in drafted if hero.continuity == "MCU")
    if drafted:
        reasons.append(
            f"This pack mixed continuities: {mcu} MCU and {comics} Comics entries, each rated on its labeled scale."
        )
        cosmic = [_label(hero) for hero in drafted if hero.tier == "cosmic"]
        if cosmic:
            reasons.append("Cosmic presence on the board: " + ", ".join(cosmic) + ".")

    if match.forfeit_winner:
        champ = p1.name if winner == "p1" else p2.name
        headline = f"{champ} wins. The rival left the hall."
    elif draw:
        headline = "The hall calls the battle a draw."
    else:
        champ = p1.name if winner == "p1" else p2.name
        headline = f"{champ} wins the battle."

    return VerdictResponse(
        matchId=match.id,
        winner=winner,  # type: ignore[arg-type]
        draw=draw,
        averages={"p1": avg1, "p2": avg2},
        totals=totals,
        cash={"p1": p1.cash, "p2": p2.cash},
        headline=headline,
        reasons=reasons,
        players=public_players,
        bothWinner=both_winner,  # type: ignore[arg-type]
        battleWinner=winner if battle is not None else None,  # type: ignore[arg-type]
        battleDraw=bool(battle.draw) if battle is not None else draw,
        forfeitWinner=match.forfeit_winner,
    )
