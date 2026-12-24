from __future__ import annotations

import random
import time
import uuid
from dataclasses import dataclass, field

from app.pack import PACK_SIZE, draw_balanced_pack
from app.roster import Character
from app.schemas import (
    ChoiceAction,
    DraftedHero,
    MatchState,
    PlayerId,
    PublicCharacter,
    PublicPlayer,
    RoundReveal,
)

STARTING_CASH = 100
TEAM_CAP = 5
BID_SECONDS = 15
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


def open_bid_clock(match: Match, turn: PlayerId | None = None) -> None:
    if match.phase != "bidding":
        match.bid_deadline = None
        match.bid_turn = None
        return
    match.bid_turn = turn if match.sequential_bids else None
    match.bid_deadline = time.time() + BID_SECONDS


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
    if match.sequential_bids:
        turn = match.bid_turn or "p1"
        if match.bids[turn] is None:
            place_bid(match, turn, 0)
        return match
    for pid in PLAYERS:
        if match.bids[pid] is None:
            place_bid(match, pid, 0)
            if match.phase != "bidding":
                break
    return match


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
                locked=match.bids[pid] is not None and match.phase == "bidding",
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
        open_bid_clock(match, "p1" if match.sequential_bids else None)


def _award(match: Match, winner: PlayerId, hero: Character, paid: int, method: str) -> None:
    player = match.players[winner]
    if len(player.team) >= TEAM_CAP:
        raise GameError(f"{player.name} already has {TEAM_CAP} heroes")
    if paid > player.cash:
        raise GameError("Winner cannot afford the winning bid")
    player.cash -= paid
    player.team.append(OwnedHero(hero=hero, paid=paid, method=method))


def _hold_reveal(match: Match) -> None:
    match.bids = {"p1": None, "p2": None}
    match.toss_winner = None
    match.toss_reason = None
    match.bid_deadline = None
    match.bid_turn = None
    match.phase = "reveal"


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
    cash = match.players[player].cash
    if amount < 0 or amount > 100:
        raise GameError("Bid must be between $0 and $100")
    if amount > cash:
        raise GameError(f"{match.players[player].name} only has ${cash} left")
    if match.bids[player] is not None:
        raise GameError("Bid already locked for this player")

    match.bids[player] = amount
    if match.bids["p1"] is None or match.bids["p2"] is None:
        if match.sequential_bids:
            waiting = "p2" if match.bids["p1"] is not None else "p1"
            open_bid_clock(match, waiting)
        return match

    hero = match.pack[match.index]
    bid1 = match.bids["p1"]
    bid2 = match.bids["p2"]
    assert bid1 is not None and bid2 is not None

    if bid1 == 0 and bid2 == 0:
        if match.ghost_caller:
            _open_toss(match, hero, "both_pass", {"p1": 0, "p2": 0}, 0)
            return match
        toss = choose_toss(match)
        match.toss_winner = toss
        match.toss_reason = "both_pass"
        match.bid_deadline = None
        match.bid_turn = None
        match.phase = "awaiting_choice"
        match.last_round = RoundReveal(
            hero=public_character(hero, reveal=True),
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
        if match.ghost_caller:
            _open_toss(match, hero, "tie_toss", {"p1": bid1, "p2": bid2}, bid1)
            return match
        winner = choose_toss(match)
        paid = bid1
        method = "tie_toss"
        toss_winner = winner

    _award(match, winner, hero, paid, method)
    match.last_round = RoundReveal(
        hero=public_character(hero, reveal=True),
        bids={"p1": bid1, "p2": bid2},
        winner=winner,
        method=method,
        paid=paid,
        tossWinner=toss_winner,
        assignedTo=winner,
    )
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
    open_bid_clock(match, "p1" if sequential_bids else None)
    return match


def new_match_id() -> str:
    return uuid.uuid4().hex[:10]
