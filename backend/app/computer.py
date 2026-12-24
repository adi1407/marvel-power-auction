from __future__ import annotations

from app.engine import GameError, Match, other, place_bid, resolve_choice
from app.schemas import PlayerId

COMPUTER_ID: PlayerId = "p2"


def computer_amount(match: Match) -> int:
    hero = match.pack[match.index]
    player = match.players[COMPUTER_ID]
    slots_left = max(1, 5 - len(player.team))
    budget = max(0, player.cash - max(0, slots_left - 1) * 4)
    power = int(hero.power or 40)
    desire = 0.12 + (power / 220)
    if hero.tier == "cosmic":
        desire += 0.12
    elif hero.tier == "elite":
        desire += 0.06
    amount = int(round(budget * desire))
    if power < 45 and player.cash < 40:
        amount = min(amount, 4)
    return max(0, min(player.cash, amount))


def act_computer(match: Match) -> Match:
    if match.phase == "bidding" and match.bids[COMPUTER_ID] is None:
        try:
            place_bid(match, COMPUTER_ID, computer_amount(match))
        except GameError:
            place_bid(match, COMPUTER_ID, 0)
        return match
    if match.phase == "awaiting_choice" and match.toss_winner == COMPUTER_ID:
        action = "take" if len(match.players[COMPUTER_ID].team) < 5 else "assign"
        resolve_choice(match, COMPUTER_ID, action)
        return match
    if match.phase == "awaiting_toss" and match.ghost_caller == COMPUTER_ID:
        from app.engine import choose_toss, decide_toss

        decide_toss(match, choose_toss(match))
    return match
