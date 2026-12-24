import os
import tempfile
import time
from pathlib import Path

TEST_DB = Path(tempfile.gettempdir()) / "mav-test-arena.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_PATH"] = str(TEST_DB)

from app.battle import close_battle, strike_damage
from app.engine import (  # noqa: E402
    assign_remaining,
    choose_toss,
    continue_round,
    decide_toss,
    new_match,
    place_bid,
    revealed_players,
    resolve_choice,
    to_state,
)
from app.pack import draw_balanced_pack
from app.records import record_room_result
from app.rooms import ROOMS
from app.roster import load_roster
from app.auth import choose_username, public_user, ranked_users
from app.store import get_user, record_result, upsert_google_user
from app.verdict import build_verdict

BANNED = {"eternity", "living-tribunal", "one-above-all", "infinity", "death"}
REQUIRED = {"emperor-doom", "franklin-richards", "strange-supreme", "beyonder", "doctor-doom"}
GHOST_EMAIL = "aditiya236choudhary@gmail.com"


def draft_until_battle(match) -> None:
    guard = 0
    while match.phase not in {"battle", "complete"}:
        guard += 1
        if guard > 80:
            raise AssertionError(f"draft stalled in {match.phase}")
        if match.phase == "reveal":
            continue_round(match)
            continue
        if match.phase == "roster_fill":
            assign_remaining(match)
            continue
        if match.phase == "awaiting_choice":
            resolve_choice(match, match.toss_winner, "take")
            continue
        if match.phase == "awaiting_toss":
            decide_toss(match, "p1")
            continue
        place_bid(match, "p1", min(match.players["p1"].cash, 12))
        place_bid(match, "p2", 0)


def finish_match(match) -> None:
    draft_until_battle(match)
    if match.phase == "battle":
        close_battle(match)


def finish_room(code: str, host_token: str, rival_token: str | None = None) -> None:
    guard = 0
    while True:
        guard += 1
        if guard > 80:
            raise AssertionError("room draft stalled")
        room = ROOMS.get(code)
        match = room.match
        assert match is not None
        if match.phase == "complete":
            return
        if match.phase == "battle":
            ROOMS.finish_battle(code, host_token)
            continue
        if match.phase == "reveal":
            ROOMS.continue_round(code, host_token)
            continue
        if match.phase == "roster_fill":
            ROOMS.fill(code, host_token)
            continue
        if match.phase == "awaiting_choice":
            token = host_token if match.toss_winner == "p1" or room.mode == "local" else (rival_token or host_token)
            ROOMS.choice(code, token, "take")
            continue
        if match.phase == "awaiting_toss":
            ROOMS.decide_toss(code, host_token, "p1", "p1" if room.mode == "local" else None)
            continue
        if room.mode == "local":
            if match.bids["p1"] is None:
                ROOMS.bid(code, host_token, min(match.players["p1"].cash, 12), "p1")
            else:
                ROOMS.bid(code, host_token, 0, "p2")
        else:
            if match.bids["p1"] is None:
                ROOMS.bid(code, host_token, min(match.players["p1"].cash, 12), None)
            else:
                ROOMS.bid(code, rival_token or host_token, 0, None)


def main() -> None:
    roster = load_roster()
    ids = {hero.id for hero in roster}
    assert len(roster) >= 159
    assert ids.isdisjoint(BANNED)
    assert REQUIRED <= ids
    assert all(hero.imageUrl for hero in roster)
    assert all(len(hero.forms) >= 2 for hero in roster)
    thor = next(hero for hero in roster if hero.id == "thor")
    thor_forms = {form.name for form in thor.forms}
    assert "Thor without Mjolnir" in thor_forms
    assert "Odinforce Thor" in thor_forms
    assert "Rune King Thor" in thor_forms

    pack = draw_balanced_pack()
    assert len(pack) == 10
    assert all(hero.formName for hero in pack)
    hidden = to_state(new_match("TEST01", "Tony", "Steve"))
    assert hidden.currentHero is not None
    assert hidden.currentHero.power is None
    assert hidden.currentHero.tier is None
    assert hidden.currentHero.form is None
    assert hidden.currentHero.formSealed is True
    assert hidden.formsRevealed is False

    named = new_match("ADI-NAME", "Adi", "Steve")
    place_bid(named, "p1", 0)
    place_bid(named, "p2", 0)
    assert named.phase == "awaiting_choice"
    assert named.toss_winner in ("p1", "p2")

    called = new_match("GHOST-CALL", "Tony", "Steve")
    called.ghost_caller = "p1"
    place_bid(called, "p1", 0)
    place_bid(called, "p2", 0)
    assert called.phase == "awaiting_toss"
    decide_toss(called, "p2")
    assert called.toss_winner == "p2"

    fair = new_match("FAIR-TOSS", "Tony", "Steve")
    fair.rng.choice = lambda _players: "p2"  # type: ignore[method-assign]
    assert choose_toss(fair) == "p2"
    place_bid(fair, "p1", 0)
    place_bid(fair, "p2", 0)
    assert fair.toss_winner == "p2"

    match = new_match("TEST02", "Tony", "Steve")
    place_bid(match, "p1", 0)
    place_bid(match, "p2", 0)
    resolve_choice(match, match.toss_winner, "assign")
    draft_until_battle(match)
    assert match.phase == "battle"
    assert match.battle is not None
    assert match.battle.clashes
    battle_state = to_state(match)
    assert battle_state.phase == "battle"
    assert battle_state.ratingsRevealed is True
    assert battle_state.formsRevealed is True
    assert battle_state.currentHero is None
    assert battle_state.battle is not None
    for player_id, team in (("p1", match.players["p1"].team), ("p2", match.players["p2"].team)):
        fighters = match.battle.fighters[player_id]
        assert len(fighters) == len(team) == 5
        for fighter, slot in zip(fighters, team, strict=True):
            assert fighter.maxHp == int(slot.hero.power or 0)
            assert fighter.heroId == slot.hero.id
    first = match.battle.clashes[0]
    assert first.p1HeroId == match.players["p1"].team[0].hero.id
    assert first.p2HeroId == match.players["p2"].team[0].hero.id
    assert first.p1Damage >= 6
    assert first.p2Damage >= 6
    ko_seen = False
    next_after_ko = False
    for clash in match.battle.clashes:
        if clash.p1Ko or clash.p2Ko:
            ko_seen = True
            if clash.p1NextId or clash.p2NextId:
                next_after_ko = True
        assert clash.p1Hp >= 0 and clash.p2Hp >= 0
    assert ko_seen
    assert next_after_ko
    assert match.battle.winner in {"p1", "p2"} or match.battle.draw
    if match.battle.winner == "p1":
        assert match.battle.p2Remaining == 0
    if match.battle.winner == "p2":
        assert match.battle.p1Remaining == 0
    close_battle(match)
    assert match.phase == "complete"
    verdict = build_verdict(match, revealed_players(match))
    assert verdict.reasons
    assert verdict.players[0].team[0].character.power
    assert verdict.players[0].team[0].character.form
    assert verdict.players[0].team[0].character.formSealed is False
    assert "battle" in verdict.headline.lower() or "draw" in verdict.headline.lower()
    assert verdict.battleWinner == match.battle.winner
    rng_damage = strike_damage(80, __import__("random").Random(1))
    assert rng_damage >= 6

    local = ROOMS.create("local", "Tony", "Steve")
    started_local = ROOMS.start(local.room.code, local.token)
    assert started_local.match is not None
    assert started_local.match.currentHero is not None
    assert started_local.match.currentHero.power is None
    assert started_local.match.currentHero.formSealed is True

    host = ROOMS.create("online", "Shuri", None)
    code = host.room.code
    ROOMS.join(code, "Okoye", "player")
    started = ROOMS.start(code, host.token)
    assert started.match is not None
    assert started.match.currentHero is not None
    assert started.match.currentHero.power is None

    adi_local = ROOMS.create("local", "ADI", "Steve")
    adi_started = ROOMS.start(adi_local.room.code, adi_local.token)
    assert adi_started.match is not None
    assert adi_started.match.currentHero is not None
    assert adi_started.match.currentHero.power is None

    ghost_user = upsert_google_user("ghost-sub", GHOST_EMAIL, "Ghost", None)
    other_user = upsert_google_user("other-sub", "steve@example.com", "Steve", None)
    ghost_room = ROOMS.create("online", "Tony", None, ghost_user)
    ghost_code = ghost_room.room.code
    rival = ROOMS.join(ghost_code, "Steve", "player", other_user)
    ghost_started = ROOMS.start(ghost_code, ghost_room.token)
    rival_view = ROOMS.view(ROOMS.get(ghost_code), rival.token)
    assert ghost_started.viewer.ghost is True
    assert ghost_started.match is not None and ghost_started.match.currentHero is not None
    assert ghost_started.match.currentHero.power is not None
    assert ghost_started.match.currentHero.form
    assert rival_view.match is not None and rival_view.match.currentHero is not None
    assert rival_view.match.currentHero.power is None
    assert rival_view.match.currentHero.form is None

    hidden_ghost = ROOMS.update_ghost(ghost_code, ghost_room.token, False, True, False, None, ghost_user)
    assert hidden_ghost.match is not None and hidden_ghost.match.currentHero is not None
    assert hidden_ghost.match.currentHero.power is None
    assert hidden_ghost.match.currentHero.form is None

    try:
        ROOMS.arm_ghost(ghost_code, rival.token, True, True, True, other_user)
        raise AssertionError("non-ghost account should not arm")
    except Exception as exc:  # noqa: BLE001
        assert "allowlisted" in str(exc).lower() or "ghost" in str(exc).lower()

    restored = ROOMS.arm_ghost(ghost_code, ghost_room.token, True, True, True, ghost_user)
    ROOMS.bid(ghost_code, ghost_room.token, 0, None)
    pending = ROOMS.bid(ghost_code, rival.token, 0, None)
    assert pending.match is not None
    assert pending.match.phase == "awaiting_toss"
    rival_pending = ROOMS.view(ROOMS.get(ghost_code), rival.token)
    assert rival_pending.match is not None
    assert rival_pending.match.ghostCaller is None
    called_room = ROOMS.decide_toss(ghost_code, ghost_room.token, "p2", None)
    assert called_room.match is not None
    assert called_room.match.tossWinner == "p2"

    clock = ROOMS.create("online", "Jane", None)
    clock_rival = ROOMS.join(clock.room.code, "Thor", "player")
    clock_started = ROOMS.start(clock.room.code, clock.token)
    assert clock_started.match is not None
    assert clock_started.match.bidSecondsLeft is not None
    assert clock_started.match.bidSecondsLeft <= 15
    room = ROOMS.get(clock.room.code)
    assert room.match is not None
    room.match.bid_deadline = time.time() - 1
    timed = ROOMS.view(ROOMS.get(clock.room.code), clock.token)
    assert timed.match is not None
    assert timed.match.phase in {"awaiting_choice", "awaiting_toss", "reveal"}

    stay = ROOMS.create("online", "Wanda", None)
    stay_rival = ROOMS.join(stay.room.code, "Vision", "player")
    ROOMS.start(stay.room.code, stay.token)
    stay_room = ROOMS.get(stay.room.code)
    stay_room.player2.last_seen = time.time() - 30
    left = ROOMS.view(ROOMS.get(stay.room.code), stay.token)
    assert left.status == "complete"
    assert left.match is not None and left.match.forfeitWinner == "p1"

    cpu = ROOMS.create("computer", "Peter", None)
    cpu_started = ROOMS.start(cpu.room.code, cpu.token)
    assert cpu_started.mode == "computer"
    assert cpu_started.match is not None
    ROOMS.bid(cpu.room.code, cpu.token, 8, None)
    cpu_after = ROOMS.view(ROOMS.get(cpu.room.code), cpu.token)
    assert cpu_after.match is not None
    assert cpu_after.match.players[1].locked or cpu_after.match.phase != "bidding"

    seat_host = ROOMS.create("online", "GhostHost", None, ghost_user)
    seated = ROOMS.seat_rival(seat_host.room.code, seat_host.token, "Named Rival", ghost_user)
    assert seated.players[1].filled is True
    assert seated.players[1].name == "Named Rival"

    named = choose_username(other_user, "IronChamp")
    assert named["name"] == "IronChamp"
    assert public_user(named)["usernameSet"] is True
    again = upsert_google_user("other-sub", "steve@example.com", "Steve From Google", None)
    assert again["name"] == "IronChamp"

    rematch_room = ROOMS.create("local", "Tony", "Steve")
    rematch_started = ROOMS.start(rematch_room.room.code, rematch_room.token)
    draft_guard = 0
    while True:
        draft_guard += 1
        if draft_guard > 80:
            raise AssertionError("local room never reached battle")
        room = ROOMS.get(rematch_room.room.code)
        match = room.match
        assert match is not None
        if match.phase == "battle":
            break
        if match.phase == "reveal":
            ROOMS.continue_round(rematch_room.room.code, rematch_room.token)
            continue
        if match.phase == "roster_fill":
            ROOMS.fill(rematch_room.room.code, rematch_room.token)
            continue
        if match.phase == "awaiting_choice":
            ROOMS.choice(rematch_room.room.code, rematch_room.token, "take")
            continue
        if match.phase == "awaiting_toss":
            ROOMS.decide_toss(rematch_room.room.code, rematch_room.token, "p1", "p1")
            continue
        if match.bids["p1"] is None:
            ROOMS.bid(rematch_room.room.code, rematch_room.token, min(match.players["p1"].cash, 12), "p1")
        else:
            ROOMS.bid(rematch_room.room.code, rematch_room.token, 0, "p2")
    live = ROOMS.view(ROOMS.get(rematch_room.room.code), rematch_room.token)
    assert live.status == "live"
    assert live.match is not None and live.match.phase == "battle"
    assert live.match.battle is not None
    assert live.match.ratingsRevealed is True
    try:
        ROOMS.rematch(rematch_room.room.code, rematch_room.token)
        raise AssertionError("rematch should wait for the battle")
    except Exception as exc:  # noqa: BLE001
        assert "battle" in str(exc).lower()
    ROOMS.finish_battle(rematch_room.room.code, rematch_room.token)
    opened = ROOMS.rematch(rematch_room.room.code, rematch_room.token)
    assert opened.room.code != rematch_room.room.code
    assert ROOMS.view(ROOMS.get(rematch_room.room.code), rematch_room.token).rematchCode == opened.room.code
    assert rematch_started.match is not None

    stats_host = upsert_google_user("stats-host", "host@example.com", "Host", None)
    stats_rival = upsert_google_user("stats-rival", "rival@example.com", "Rival", None)
    stats_room = ROOMS.create("online", "Host", None, stats_host)
    stats_code = stats_room.room.code
    stats_join = ROOMS.join(stats_code, "Rival", "player", stats_rival)
    ROOMS.start(stats_code, stats_room.token)
    finish_room(stats_code, stats_room.token, stats_join.token)
    finished = ROOMS.require_match(ROOMS.get(stats_code))
    stats_verdict = build_verdict(finished, revealed_players(finished))
    record_room_result(ROOMS.get(stats_code), stats_verdict)
    record_room_result(ROOMS.get(stats_code), stats_verdict)
    host_profile = get_user("stats-host")
    rival_profile = get_user("stats-rival")
    assert host_profile is not None and rival_profile is not None
    assert host_profile["matches"] == 1
    assert rival_profile["matches"] == 1
    assert host_profile["wins"] + host_profile["losses"] + host_profile["draws"] == 1
    if stats_verdict.bothWinner == "p1":
        assert host_profile["both_wins"] == 1
    if stats_verdict.bothWinner == "p2":
        assert rival_profile["both_wins"] == 1

    rank_a = upsert_google_user("rank-a", "a@example.com", "Alpha", None)
    rank_b = upsert_google_user("rank-b", "b@example.com", "Beta", None)
    rank_c = upsert_google_user("rank-c", "c@example.com", "Gamma", None)
    record_result(rank_a["id"], "win", 70, both_win=True)
    record_result(rank_a["id"], "win", 60, both_win=False)
    record_result(rank_b["id"], "win", 90, both_win=True)
    record_result(rank_b["id"], "win", 90, both_win=True)
    record_result(rank_c["id"], "win", 99, both_win=True)
    ordered = [item["id"] for item in ranked_users() if item["id"] in {"rank-a", "rank-b", "rank-c"}]
    assert ordered == ["rank-b", "rank-a", "rank-c"]

    os.environ["HALL_RESTORE"] = "1"
    from app.store import apply_restore_seed, connect, persist_hall, repair_restored_power, reset_store

    reset_store()
    connect()
    apply_restore_seed()
    restored_adi = get_user("104175541125715010585")
    restored_jiv = get_user("restored-jivanshu")
    restored_kumar = get_user("109674883314103324639")
    restored_yuvraj = get_user("105173996461970908214")
    restored_crowd = get_user("104086855122577467034")
    assert restored_adi is not None and restored_adi["wins"] == 11 and restored_adi["matches"] == 11
    assert restored_adi["power_sum"] == 729.3
    assert restored_adi["both_wins"] == 6
    assert restored_kumar is not None and restored_kumar["wins"] == 11 and restored_kumar["matches"] == 21
    assert restored_crowd is not None and restored_crowd["wins"] == 10 and restored_crowd["matches"] == 20
    assert restored_yuvraj is not None and restored_yuvraj["wins"] == 3 and restored_yuvraj["matches"] == 10
    assert restored_jiv is not None and restored_jiv["losses"] == 5 and restored_jiv["matches"] == 5
    assert not repair_restored_power()
    claimed = upsert_google_user("jiv-sub", "jiv@example.com", "Jivanshu", None)
    assert claimed["losses"] == 5
    assert get_user("restored-jivanshu") is None
    persist_hall()
    os.environ.pop("HALL_RESTORE", None)

    print("roster", len(roster))
    print("room", code)
    print("headline", verdict.headline)
    print("ok")


if __name__ == "__main__":
    main()
