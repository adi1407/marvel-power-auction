from __future__ import annotations

from app.engine import Match
from app.schemas import DraftedHero, PublicCharacter, PublicPlayer, VerdictResponse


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


def build_verdict(match: Match, public_players: list[PublicPlayer]) -> VerdictResponse:
    p1, p2 = public_players
    avg1 = _average(p1.team)
    avg2 = _average(p2.team)
    totals = {
        "p1": sum(_power(slot) for slot in p1.team),
        "p2": sum(_power(slot) for slot in p2.team),
    }

    winner = None
    draw = False
    if not p1.team and not p2.team:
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

    reasons: list[str] = []
    if not p1.team or not p2.team:
        empty = p1.name if not p1.team else p2.name
        reasons.append(f"{empty} finished with no heroes, so the other roster takes the field by forfeit.")
    elif avg1 is not None and avg2 is not None:
        reasons.append(
            f"{p1.name} averaged {avg1:.1f} power across {len(p1.team)} heroes. "
            f"{p2.name} averaged {avg2:.1f} across {len(p2.team)}."
        )
        gap = abs(avg1 - avg2)
        if gap >= 12:
            reasons.append("The margin is dominant. One roster simply carried a higher class of power.")
        elif gap >= 5:
            reasons.append("A clear edge. The winning average stayed ahead through the full draft.")
        elif gap > 0:
            reasons.append("A photo finish. A single weaker pickup would have flipped this verdict.")
        else:
            reasons.append("The averages locked even. Remaining cash broke the stalemate, or the match is a draw.")

    if len(p1.team) != len(p2.team) and p1.team and p2.team:
        reasons.append(
            "Team sizes were uneven. Average power, not total power, decided the winner, "
            "so a cheap weak hero could drag a roster down."
        )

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

    if draw:
        headline = "The hall calls it a draw."
    else:
        champ = p1.name if winner == "p1" else p2.name
        headline = f"{champ} wins the Power Auction."

    return VerdictResponse(
        matchId=match.id,
        winner=winner,
        draw=draw,
        averages={"p1": avg1, "p2": avg2},
        totals=totals,
        cash={"p1": p1.cash, "p2": p2.cash},
        headline=headline,
        reasons=reasons,
        players=public_players,
    )
