from __future__ import annotations

import random
import time
import uuid
from dataclasses import dataclass, field

from app.pack import PACK_SIZE, draw_balanced_pack, draw_replacement
from app.roles import role_for_hero
from app.roster import Character
from app.schemas import (
    ChoiceAction,
    DraftedHero,
    MatchState,
    PlayerId,
    PublicCharacter,
    PublicPlayer,
    RoundReveal,
    BidTick,
)

STARTING_CASH = 100
TEAM_CAP = 5
BID_SECONDS = 15
RAISE_SECONDS = 5
STARTING_SKIPS = 2
PLAYERS: tuple[PlayerId, PlayerId] = ("p1", "p2")


class GameError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class OwnedHero:
    hero: Character
    paid: int
    method: str


@dataclass
class Player:
    id: PlayerId
    name: str
    cash: int = STARTING_CASH
    team: list[OwnedHero] = field(default_factory=list)
    skips: int = STARTING_SKIPS
    unlimited_skips: bool = False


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
    ghost_caller: PlayerId | None = None
    rng: random.Random = field(default_factory=random.Random)
    battle: object | None = None
    bid_deadline: float | None = None
    bid_turn: PlayerId | None = None
    sequential_bids: bool = False
    forfeit_winner: PlayerId | None = None
    high_bid: int = 0
    high_bidder: PlayerId | None = None
    skip_offer: bool = False
    bid_ticker: list[dict[str, str | int]] = field(default_factory=list)
    skip_gained: PlayerId | None = None
    replaced_hero: bool = False


def other(player: PlayerId) -> PlayerId:
    return "p2" if player == "p1" else "p1"


def choose_toss(match: Match) -> PlayerId:
    return match.rng.choice(PLAYERS)


def _open_toss(match: Match, hero: Character, reason: str, bids: dict[str, int], paid: int) -> None:
    match.toss_winner = None
    match.toss_reason = reason
    match.bid_deadline = None
    match.bid_turn = None
    match.phase = "awaiting_toss"
    match.last_round = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids=bids,
        winner=None,
        method=reason,
        paid=paid,
        tossWinner=None,
    )


def public_character(hero: Character, reveal: bool, reveal_forms: bool | None = None) -> PublicCharacter:
    show_form = reveal if reveal_forms is None else reveal_forms
    form_name = hero.formName if show_form else None
    abilities = (hero.formAbilities or hero.abilities) if show_form else (hero.baseAbilities or hero.abilities)
    blurb = (hero.formBlurb or hero.blurb) if show_form else (hero.baseBlurb or hero.blurb)
    return PublicCharacter(
        id=hero.id,
        name=form_name or hero.name,
        alias=hero.alias,
        continuity=hero.continuity,
        power=hero.power if reveal else None,
        tier=hero.tier if reveal else None,
        abilities=abilities,
        blurb=blurb,
        imageUrl=hero.imageUrl,
        form=form_name,
        formSealed=not show_form,
        baseName=hero.name,
        role=role_for_hero(hero) if reveal else None,
    )


def public_draft(slot: OwnedHero, reveal: bool, reveal_forms: bool | None = None) -> DraftedHero:
    return DraftedHero(
        character=public_character(slot.hero, reveal, reveal_forms),
        paid=slot.paid,
        method=slot.method,
    )


def bid_seconds_left(match: Match) -> int | None:
    if match.phase != "bidding" or match.bid_deadline is None:
        return None
    return max(0, int(match.bid_deadline - time.time() + 0.999))


def opener_for(match: Match) -> PlayerId:
    return "p1" if match.index % 2 == 0 else "p2"


def can_skip(player: Player) -> bool:
    return player.unlimited_skips or player.skips > 0


def open_bid_clock(match: Match, turn: PlayerId | None = None, seconds: int | None = None) -> None:
    if match.phase != "bidding":
        match.bid_deadline = None
        match.bid_turn = None
        return
    match.bid_turn = turn or opener_for(match)
    window = seconds if seconds is not None else (RAISE_SECONDS if match.high_bidder else BID_SECONDS)
    match.bid_deadline = time.time() + window


def remaining_pack(match: Match) -> list[Character]:
    if match.index >= len(match.pack):
        return []
    return match.pack[match.index :]


def set_next_hero(match: Match, hero_id: str) -> Match:
    if match.phase not in {"bidding", "awaiting_toss", "awaiting_choice", "roster_fill", "reveal"}:
        raise GameError("The next hero can only be chosen during the draft")
    target = None
    for index in range(match.index, len(match.pack)):
        if match.pack[index].id == hero_id:
            target = index
            break
    if target is None:
        raise GameError("That hero is not left in this pack")
    if match.phase == "reveal":
        # Swap into the upcoming slot so the slam stays ordinary.
        upcoming = match.index + 1
        if upcoming >= len(match.pack):
            raise GameError("No next hero remains")
        if target < upcoming:
            raise GameError("That hero already left the block")
        match.pack[upcoming], match.pack[target] = match.pack[target], match.pack[upcoming]
        return match
    match.pack[match.index], match.pack[target] = match.pack[target], match.pack[match.index]
    return match


def expire_bids(match: Match) -> Match:
    if match.phase != "bidding" or match.bid_deadline is None:
        return match
    if time.time() < match.bid_deadline:
        return match
    turn = match.bid_turn or opener_for(match)
    if match.skip_offer:
        return skip_hero(match, turn, consume=False)
    if match.high_bidder is None:
        return skip_hero(match, turn, consume=False)
    return _sell_high_bid(match)


def forfeit_match(match: Match, winner: PlayerId) -> Match:
    if match.phase == "complete":
        return match
    match.forfeit_winner = winner
    match.phase = "complete"
    match.bid_deadline = None
    match.bid_turn = None
    return match


def current_hero(match: Match) -> Character | None:
    if match.phase in {"complete", "lobby", "battle"} or match.index >= len(match.pack):
        return None
    return match.pack[match.index]


def revealed_players(match: Match) -> list[PublicPlayer]:
    return public_players(match, reveal=True, reveal_forms=True)


def public_players(match: Match, reveal: bool = False, reveal_forms: bool | None = None) -> list[PublicPlayer]:
    result: list[PublicPlayer] = []
    for pid in PLAYERS:
        player = match.players[pid]
        result.append(
            PublicPlayer(
                id=pid,
                name=player.name,
                cash=player.cash,
                team=[public_draft(slot, reveal, reveal_forms) for slot in player.team],
                locked=match.high_bidder == pid and match.phase == "bidding",
                skips=player.skips,
                unlimitedSkips=player.unlimited_skips,
            )
        )
    return result


def _pack_hero(match: Match, hero_id: str) -> Character | None:
    for hero in match.pack:
        if hero.id == hero_id:
            return hero
    return None


def to_state(match: Match, reveal: bool | None = None, reveal_forms: bool | None = None) -> MatchState:
    show = match.phase in {"complete", "battle"} if reveal is None else reveal
    show_forms = show if reveal_forms is None else reveal_forms
    hero = current_hero(match)
    last = match.last_round
    last_source = _pack_hero(match, last.hero.id) if last else None
    battle = match.battle
    return MatchState(
        id=match.id,
        phase=match.phase,  # type: ignore[arg-type]
        roundIndex=match.index,
        packSize=PACK_SIZE,
        teamCap=TEAM_CAP,
        ratingsRevealed=show,
        formsRevealed=show_forms,
        currentHero=public_character(hero, show, show_forms) if hero else None,
        players=public_players(match, reveal=show, reveal_forms=show_forms),
        lastRound=(
            RoundReveal(
                hero=public_character(last_source, show, show_forms) if last_source else last.hero,
                bids=last.bids,
                winner=last.winner,
                method=last.method,
                paid=last.paid,
                tossWinner=last.tossWinner,
                assignedTo=last.assignedTo,
            )
            if last
            else None
        ),
        tossWinner=match.toss_winner,
        tossReason=match.toss_reason,
        ghostCaller=match.ghost_caller,
        battle=battle if battle is not None else None,  # type: ignore[arg-type]
        bidDeadline=match.bid_deadline,
        bidSecondsLeft=bid_seconds_left(match),
        bidTurn=match.bid_turn,
        forfeitWinner=match.forfeit_winner,
        highBid=match.high_bid,
        highBidder=match.high_bidder,
        skipOffer=match.skip_offer,
        bidTicker=[
            BidTick(playerId=str(item["playerId"]), name=str(item["name"]), amount=int(item["amount"]))  # type: ignore[arg-type]
            for item in match.bid_ticker[-3:]
        ],
        skipGained=match.skip_gained,
        replacedHero=match.replaced_hero,
        minBid=(match.high_bid + 1) if match.high_bidder else 1,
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
        from app.battle import begin_battle

        begin_battle(match)
        return
    if any(roster_full(match, pid) for pid in PLAYERS):
        match.phase = "roster_fill"
        match.bid_deadline = None
        match.bid_turn = None
    else:
        match.phase = "bidding"
        _reset_auction(match)
        open_bid_clock(match, opener_for(match), BID_SECONDS)


def _award(match: Match, winner: PlayerId, hero: Character, paid: int, method: str) -> None:
    player = match.players[winner]
    if len(player.team) >= TEAM_CAP:
        raise GameError(f"{player.name} already has {TEAM_CAP} heroes")
    if paid > player.cash:
        raise GameError("Winner cannot afford the winning bid")
    player.cash -= paid
    player.team.append(OwnedHero(hero=hero, paid=paid, method=method))
    if not player.unlimited_skips:
        player.skips += 1
    match.skip_gained = winner


def _reset_auction(match: Match) -> None:
    match.bids = {"p1": None, "p2": None}
    match.high_bid = 0
    match.high_bidder = None
    match.skip_offer = False
    match.bid_ticker = []
    match.replaced_hero = False
    match.skip_gained = None


def _hold_reveal(match: Match) -> None:
    match.bids = {"p1": None, "p2": None}
    match.toss_winner = None
    match.toss_reason = None
    match.bid_deadline = None
    match.bid_turn = None
    match.high_bid = 0
    match.high_bidder = None
    match.skip_offer = False
    match.phase = "reveal"


def _sell_high_bid(match: Match) -> Match:
    if match.high_bidder is None:
        raise GameError("No high bid is live")
    hero = match.pack[match.index]
    winner = match.high_bidder
    paid = match.high_bid
    _award(match, winner, hero, paid, "high_bid")
    match.last_round = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids={"p1": match.high_bid if winner == "p1" else 0, "p2": match.high_bid if winner == "p2" else 0},
        winner=winner,
        method="high_bid",
        paid=paid,
        assignedTo=winner,
    )
    _hold_reveal(match)
    return match


def _replace_current_hero(match: Match) -> bool:
    used = {hero.id for hero in match.pack}
    replacement = draw_replacement(used, match.rng)
    if replacement is None:
        return False
    match.pack[match.index] = replacement
    match.replaced_hero = True
    return True


def continue_round(match: Match) -> Match:
    if match.phase != "reveal":
        raise GameError("This round is waiting on a champion, not a continue")
    match.index += 1
    match.last_round = match.last_round
    _sync_phase(match)
    return match


def place_bid(match: Match, player: PlayerId, amount: int) -> Match:
    if match.phase != "bidding":
        raise GameError("This round is not accepting bids")
    if player not in PLAYERS:
        raise GameError("Unknown player")
    if roster_full(match, "p1") or roster_full(match, "p2"):
        raise GameError("A roster is already full. Assign the remaining heroes by hand.")
    if match.skip_offer:
        raise GameError("This hero is waiting on a take or a skip")
    if match.bid_turn and player != match.bid_turn:
        raise GameError("Wait for your turn to raise")
    cash = match.players[player].cash
    minimum = (match.high_bid + 1) if match.high_bidder else 1
    if amount < minimum or amount > 100:
        raise GameError(f"Raise at least ${minimum}")
    if amount > cash:
        raise GameError(f"{match.players[player].name} only has ${cash} left")

    match.bids[player] = amount
    match.high_bid = amount
    match.high_bidder = player
    match.bid_ticker.append({"playerId": player, "name": match.players[player].name, "amount": amount})
    match.bid_ticker = match.bid_ticker[-3:]
    open_bid_clock(match, other(player), RAISE_SECONDS)
    return match


def skip_hero(match: Match, player: PlayerId, consume: bool = True) -> Match:
    if match.phase != "bidding":
        raise GameError("This round is not accepting skips")
    if player not in PLAYERS:
        raise GameError("Unknown player")
    if match.bid_turn and player != match.bid_turn:
        raise GameError("Wait for your turn to skip")
    actor = match.players[player]
    if consume:
        if not can_skip(actor):
            raise GameError("No skips left")
        if not actor.unlimited_skips:
            actor.skips -= 1

    if match.high_bidder is not None:
        return _sell_high_bid(match)

    if match.skip_offer:
        return _discard_and_replace(match)

    match.skip_offer = True
    open_bid_clock(match, other(player), BID_SECONDS)
    return match


def take_free(match: Match, player: PlayerId) -> Match:
    if match.phase != "bidding" or not match.skip_offer:
        raise GameError("No skipped hero is waiting to be taken")
    if match.bid_turn and player != match.bid_turn:
        raise GameError("Wait for your turn to take this hero")
    if match.high_bidder is not None:
        raise GameError("This hero already has a live bid")
    hero = match.pack[match.index]
    _award(match, player, hero, 0, "skip_take")
    match.last_round = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids={"p1": 0, "p2": 0},
        winner=player,
        method="skip_take",
        paid=0,
        assignedTo=player,
    )
    _hold_reveal(match)
    return match


def _discard_and_replace(match: Match) -> Match:
    hero = match.pack[match.index]
    discarded = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids={"p1": 0, "p2": 0},
        winner=None,
        method="discarded",
        paid=0,
    )
    if _replace_current_hero(match):
        match.last_round = discarded
        match.skip_offer = False
        match.high_bid = 0
        match.high_bidder = None
        match.bid_ticker = []
        match.bids = {"p1": None, "p2": None}
        open_bid_clock(match, opener_for(match), BID_SECONDS)
        return match
    match.last_round = discarded
    _hold_reveal(match)
    return match


def decide_toss(match: Match, winner: PlayerId) -> Match:
    if match.phase != "awaiting_toss":
        raise GameError("No coin-toss call is pending")
    if winner not in PLAYERS:
        raise GameError("Choose which champion wins the toss")
    if match.ghost_caller is None:
        raise GameError("No ghost caller is set for this toss")
    hero = match.pack[match.index]
    reason = match.toss_reason
    last = match.last_round
    if reason == "both_pass":
        match.toss_winner = winner
        match.phase = "awaiting_choice"
        match.last_round = RoundReveal(
            hero=public_character(hero, reveal=True),
            bids={"p1": 0, "p2": 0},
            winner=None,
            method="both_pass",
            paid=0,
            tossWinner=winner,
        )
        return match
    if reason != "tie_toss" or last is None:
        raise GameError("This toss call is incomplete")
    paid = last.paid
    _award(match, winner, hero, paid, "tie_toss")
    match.last_round = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids=last.bids,
        winner=winner,
        method="tie_toss",
        paid=paid,
        tossWinner=winner,
        assignedTo=winner,
    )
    _hold_reveal(match)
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
        hero=public_character(hero, reveal=True),
        bids={"p1": 0, "p2": 0},
        winner=receiver,
        method=method,
        paid=0,
        tossWinner=player,
        assignedTo=receiver,
    )
    _hold_reveal(match)
    return match


def assign_remaining(match: Match) -> Match:
    if match.phase != "roster_fill":
        raise GameError("No remaining-card assignment is waiting")
    receiver = open_receiver(match)
    if receiver is None:
        raise GameError("Both rosters still have room")
    hero = match.pack[match.index]
    _award(match, receiver, hero, 0, "roster_full")
    match.last_round = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids={"p1": 0, "p2": 0},
        winner=receiver,
        method="roster_full",
        paid=0,
        assignedTo=receiver,
    )
    _hold_reveal(match)
    return match


def new_match(match_id: str, player1: str, player2: str, sequential_bids: bool = False) -> Match:
    match = Match(
        id=match_id,
        players={
            "p1": Player(id="p1", name=player1.strip()),
            "p2": Player(id="p2", name=player2.strip()),
        },
        pack=draw_balanced_pack(),
        sequential_bids=sequential_bids,
    )
    open_bid_clock(match, opener_for(match), BID_SECONDS)
    return match


def new_match_id() -> str:
    return uuid.uuid4().hex[:10]
