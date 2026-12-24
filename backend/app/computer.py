from __future__ import annotations

from app.engine import GameError, Match, can_skip, place_bid, resolve_choice, skip_hero, take_free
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


def _wants_hero(match: Match) -> bool:
    hero = match.pack[match.index]
    power = int(hero.power or 40)
    if hero.tier in {"cosmic", "elite"}:
        return True
    if len(match.players[COMPUTER_ID].team) < 3:
        return power >= 40
    return power >= 50


def act_computer(match: Match) -> Match:
    if match.phase == "bidding" and match.bid_turn == COMPUTER_ID:
        player = match.players[COMPUTER_ID]
        power = int(match.pack[match.index].power or 40)
        try:
            if match.skip_offer:
                if _wants_hero(match):
                    take_free(match, COMPUTER_ID)
                elif can_skip(player):
                    skip_hero(match, COMPUTER_ID)
                else:
                    take_free(match, COMPUTER_ID)
                return match
            desire = computer_amount(match)
            minimum = (match.high_bid + 1) if match.high_bidder else 1
            if desire >= minimum and player.cash >= minimum and (_wants_hero(match) or match.high_bidder is None):
                raise_to = min(player.cash, max(minimum, desire))
                place_bid(match, COMPUTER_ID, raise_to)
                return match
            if can_skip(player) and (power < 48 or match.high_bid >= desire):
                skip_hero(match, COMPUTER_ID)
                return match
            if player.cash >= minimum and match.high_bidder is None:
                place_bid(match, COMPUTER_ID, minimum)
        except GameError:
            if match.skip_offer:
                try:
                    take_free(match, COMPUTER_ID)
                except GameError:
                    pass
            elif match.high_bidder is None and player.cash >= 1:
                try:
                    place_bid(match, COMPUTER_ID, 1)
                except GameError:
                    pass
        return match
    if match.phase == "awaiting_choice" and match.toss_winner == COMPUTER_ID:
        action = "take" if len(match.players[COMPUTER_ID].team) < 5 else "assign"
        resolve_choice(match, COMPUTER_ID, action)
        return match
    if match.phase == "awaiting_toss" and match.ghost_caller == COMPUTER_ID:
        from app.engine import choose_toss, decide_toss

        decide_toss(match, choose_toss(match))
    return match
