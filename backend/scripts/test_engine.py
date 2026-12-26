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
    continue_round,
    expire_bids,
    new_match,
    place_bid,
    revealed_players,
    skip_hero,
    take_free,
    to_state,
)
from app.pack import draw_balanced_pack
from app.records import record_room_result
from app.rooms import ROOMS
from app.roster import load_roster
from app.auth import choose_username, public_user, ranked_users
from app.store import get_user, list_hall_feats, record_result, upsert_google_user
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
            raise AssertionError("secret-bid toss should not appear in the open auction")
        if match.phase == "awaiting_toss":
            raise AssertionError("secret-bid toss should not appear in the open auction")
        if match.skip_offer:
            take_free(match, match.bid_turn or "p1")
            continue
        turn = match.bid_turn or "p1"
        if match.high_bidder is None:
            place_bid(match, turn, min(match.players[turn].cash, 12))
        else:
            skip_hero(match, turn)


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
        if match.phase in {"awaiting_choice", "awaiting_toss"}:
            raise AssertionError("secret-bid toss should not appear in the open auction")
        turn = match.bid_turn or "p1"
        token = host_token if room.mode in {"local", "computer"} or turn == "p1" else (rival_token or host_token)
        player = turn if room.mode == "local" else None
        if match.skip_offer:
            ROOMS.take(code, token, player)
        elif match.high_bidder is None:
            ROOMS.bid(code, token, min(match.players[turn].cash, 12), player)
        else:
            ROOMS.skip(code, token, player)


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
    assert hidden.currentHero.role is None

    from app.alerts import list_alerts, publish_alert
    from app.roles import HALL_ROLES, role_for_hero

    assert all(role_for_hero(hero) in HALL_ROLES for hero in roster)
    publish_alert("room", "Rival room open", "Host opened room TEST01.", "TEST01", "host-1")
    assert list_alerts(0, "host-1") == []
    rival_alerts = list_alerts(0, "rival-1")
    assert rival_alerts and rival_alerts[-1]["roomCode"] == "TEST01"
    publish_alert("challenge", "Challenge issued", "Host challenged Rival.", "TEST02", "host-1", "rival-1")
    assert all(row["kind"] != "challenge" for row in list_alerts(0, "other-1"))
    assert any(row["kind"] == "challenge" for row in list_alerts(0, "rival-1"))

    named = new_match("ADI-NAME", "Adi", "Steve")
    assert named.players["p1"].skips == 2
    assert named.players["p2"].skips == 2
    assert named.bid_turn == "p1"
    place_bid(named, "p1", 3)
    assert named.high_bid == 3 and named.high_bidder == "p1"
    assert named.bid_turn == "p2"
    try:
        place_bid(named, "p2", 3)
        raise AssertionError("equal raise should fail")
    except Exception as exc:  # noqa: BLE001
        assert "at least" in str(exc).lower() or "raise" in str(exc).lower()
    place_bid(named, "p2", 4)
    skip_hero(named, "p1")
    assert named.phase == "reveal"
    assert named.last_round is not None and named.last_round.winner == "p2"
    assert named.last_round.paid == 4
    assert named.players["p2"].skips == 3

    skipped = new_match("SKIP-FREE", "Tony", "Steve")
    skip_hero(skipped, "p1")
    assert skipped.skip_offer is True
    assert skipped.bid_turn == "p2"
    take_free(skipped, "p2")
    assert skipped.phase == "reveal"
    assert skipped.last_round is not None and skipped.last_round.method == "skip_take"
    assert skipped.players["p2"].cash == 100
    assert skipped.players["p2"].skips == 3

    dumped = new_match("BOTH-SKIP", "Tony", "Steve")
    first_id = dumped.pack[0].id
    skip_hero(dumped, "p1")
    skip_hero(dumped, "p2")
    assert dumped.phase == "bidding"
    assert dumped.replaced_hero is True
    assert dumped.pack[0].id != first_id
    assert dumped.bid_turn == "p1"

    opened = new_match("EVEN-OPEN", "Tony", "Steve")
    place_bid(opened, "p1", 2)
    skip_hero(opened, "p2")
    continue_round(opened)
    assert opened.index == 1
    assert opened.bid_turn == "p2"

    clock_open = new_match("CLOCK-OPEN", "Tony", "Steve")
    clock_open.bid_deadline = time.time() - 1
    expire_bids(clock_open)
    assert clock_open.skip_offer is True
    assert clock_open.bid_turn == "p2"

    clock_raise = new_match("CLOCK-RAISE", "Tony", "Steve")
    place_bid(clock_raise, "p1", 5)
    clock_raise.bid_deadline = time.time() - 1
    expire_bids(clock_raise)
    assert clock_raise.phase == "reveal"
    assert clock_raise.last_round is not None and clock_raise.last_round.winner == "p1"
    assert clock_raise.last_round.paid == 5

    ghost_skips = new_match("GHOST-SKIP", "Tony", "Steve")
    ghost_skips.players["p1"].unlimited_skips = True
    ghost_skips.players["p1"].skips = 0
    skip_hero(ghost_skips, "p1")
    assert ghost_skips.skip_offer is True

    match = new_match("TEST02", "Tony", "Steve")
    place_bid(match, "p1", 2)
    skip_hero(match, "p2")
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
    for player in battle_state.players:
        for slot in player.team:
            assert slot.character.role in HALL_ROLES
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
    assert restored.match is not None
    assert restored.match.players[0].unlimitedSkips is True
    rival_skips = ROOMS.view(ROOMS.get(ghost_code), rival.token)
    assert rival_skips.match is not None
    assert rival_skips.match.players[0].unlimitedSkips is False
    ghost_match = ROOMS.require_match(ROOMS.get(ghost_code))
    ghost_match.players["p1"].unlimited_skips = True
    ghost_match.players["p1"].skips = 0
    skipped_room = ROOMS.skip(ghost_code, ghost_room.token, None)
    assert skipped_room.match is not None
    assert skipped_room.match.skipOffer is True
    taken = ROOMS.take(ghost_code, rival.token, None)
    assert taken.match is not None
    assert taken.match.phase == "reveal"
    assert taken.match.lastRound is not None and taken.match.lastRound.method == "skip_take"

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
    assert timed.match.phase == "bidding"
    assert timed.match.skipOffer is True
    assert timed.match.bidTurn == "p2"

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
    assert cpu_after.match.highBid >= 8 or cpu_after.match.phase != "bidding" or cpu_after.match.skipOffer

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
        if match.phase in {"awaiting_choice", "awaiting_toss"}:
            raise AssertionError("secret-bid toss should not appear in the open auction")
        turn = match.bid_turn or "p1"
        if match.skip_offer:
            ROOMS.take(rematch_room.room.code, rematch_room.token, turn)
        elif match.high_bidder is None:
            ROOMS.bid(rematch_room.room.code, rematch_room.token, min(match.players[turn].cash, 12), turn)
        else:
            ROOMS.skip(rematch_room.room.code, rematch_room.token, turn)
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
    from app.store import history_for, skills_for, titles_for

    host_history = history_for("stats-host")
    assert host_history and host_history[0]["hall_role"] in HALL_ROLES
    assert sum(row["picks"] for row in skills_for("stats-host")) == 5
    host_board = next(item for item in ranked_users() if item["id"] == "stats-host")
    assert host_board["skillMap"]
    if host_profile["wins"]:
        assert any(row["title_key"] == "hall-victor" for row in titles_for("stats-host"))
        assert host_board["titles"]
    if stats_verdict.bothWinner == "p1":
        assert host_profile["both_wins"] == 1
    if stats_verdict.bothWinner == "p2":
        assert rival_profile["both_wins"] == 1
    feats = {item["feat_key"]: item for item in list_hall_feats()}
    assert "gods" in feats
    assert feats["gods"]["paid"] >= 0

    cpu_feats_before = list_hall_feats()
    cpu_room = ROOMS.create("computer", "Peter", None, stats_host)
    ROOMS.start(cpu_room.room.code, cpu_room.token)
    cpu_guard = 0
    while True:
        cpu_guard += 1
        if cpu_guard > 80:
            raise AssertionError("computer draft stalled")
        cpu_match_live = ROOMS.require_match(ROOMS.get(cpu_room.room.code))
        if cpu_match_live.phase == "complete":
            break
        if cpu_match_live.phase == "battle":
            ROOMS.finish_battle(cpu_room.room.code, cpu_room.token)
            continue
        if cpu_match_live.phase == "reveal":
            ROOMS.continue_round(cpu_room.room.code, cpu_room.token)
            continue
        if cpu_match_live.phase == "roster_fill":
            ROOMS.fill(cpu_room.room.code, cpu_room.token)
            continue
        if cpu_match_live.bid_turn == "p1":
            if cpu_match_live.skip_offer:
                ROOMS.take(cpu_room.room.code, cpu_room.token, None)
            elif cpu_match_live.high_bidder is None:
                ROOMS.bid(cpu_room.room.code, cpu_room.token, min(cpu_match_live.players["p1"].cash, 8), None)
            elif cpu_match_live.players["p1"].skips > 0:
                ROOMS.skip(cpu_room.room.code, cpu_room.token, None)
            else:
                raise_to = cpu_match_live.high_bid + 1
                if raise_to > cpu_match_live.players["p1"].cash:
                    raise AssertionError("computer test player cannot raise")
                ROOMS.bid(cpu_room.room.code, cpu_room.token, raise_to, None)
        else:
            ROOMS.view(ROOMS.get(cpu_room.room.code), cpu_room.token)
    cpu_match = ROOMS.require_match(ROOMS.get(cpu_room.room.code))
    cpu_verdict = build_verdict(cpu_match, revealed_players(cpu_match))
    record_room_result(ROOMS.get(cpu_room.room.code), cpu_verdict)
    assert list_hall_feats() == cpu_feats_before
    assert skills_for("stats-host")  # computer practice must not wipe ranked skill picks
    assert sum(row["picks"] for row in skills_for("stats-host")) == 5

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
    assert restored_adi is not None and restored_adi["wins"] == 22 and restored_adi["matches"] == 22
    assert restored_adi["losses"] == 0
    assert restored_adi["power_sum"] == 1460.8
    assert restored_adi["both_wins"] == 15
    assert restored_kumar is not None and restored_kumar["wins"] == 13 and restored_kumar["matches"] == 35
    assert restored_kumar["losses"] == 22 and restored_kumar["both_wins"] == 12
    assert restored_crowd is not None and restored_crowd["wins"] == 13 and restored_crowd["matches"] == 27
    assert restored_yuvraj is not None and restored_yuvraj["wins"] == 3 and restored_yuvraj["matches"] == 10
    assert restored_jiv is not None and restored_jiv["losses"] == 5 and restored_jiv["matches"] == 5
    assert not repair_restored_power()
    claimed = upsert_google_user("jiv-sub", "jiv@example.com", "Jivanshu", None)
    assert claimed["losses"] == 5
    assert get_user("restored-jivanshu") is None

    from app.store import history_for, record_history, repair_latest_loss

    adi_id = "104175541125715010585"
    kumar_id = "109674883314103324639"
    crowd_id = "104086855122577467034"
    conn = connect()
    restored_history = history_for(adi_id)
    assert len(restored_history) == 5
    assert restored_history[0]["match_id"] == "5BC9XL:5BC9XL"
    assert restored_history[0]["outcome"] == "win"
    conn.execute(
        "UPDATE users SET matches = 22, wins = 20, losses = 2, both_wins = 14, power_sum = 1460.8 WHERE id = ?",
        (adi_id,),
    )
    conn.execute(
        "UPDATE users SET matches = 35, wins = 15, losses = 20, both_wins = 13, power_sum = 1855 WHERE id = ?",
        (kumar_id,),
    )
    conn.execute(
        "UPDATE match_history SET outcome = 'loss', both_win = 0 WHERE user_id = ? AND match_id = ?",
        (adi_id, "5BC9XL:5BC9XL"),
    )
    conn.execute(
        "UPDATE match_history SET outcome = 'win', both_win = 0 WHERE user_id = ? AND match_id = ?",
        (kumar_id, "5BC9XL:5BC9XL"),
    )
    conn.execute(
        "UPDATE match_history SET outcome = 'loss', both_win = 0 WHERE user_id = ? AND match_id = ?",
        (adi_id, "K3BC2C:K3BC2C"),
    )
    conn.execute(
        "UPDATE match_history SET outcome = 'win', both_win = 1 WHERE user_id = ? AND match_id = ?",
        (kumar_id, "K3BC2C:K3BC2C"),
    )
    conn.commit()
    crowd_before = dict(get_user(crowd_id) or {})
    for index in range(9):
        record_history(adi_id, f"OLD{index}:OLD{index}", "Rival", "win", False, 60 + index, "online", True)
    assert repair_latest_loss()
    assert not repair_latest_loss()
    flipped_adi = get_user(adi_id)
    flipped_kumar = get_user(kumar_id)
    crowd_after = get_user(crowd_id)
    assert flipped_adi is not None and flipped_adi["wins"] == 22 and flipped_adi["losses"] == 0
    assert flipped_adi["both_wins"] == 15 and flipped_adi["matches"] == 22
    assert flipped_adi["power_sum"] == 1460.8
    assert flipped_kumar is not None and flipped_kumar["wins"] == 13 and flipped_kumar["losses"] == 22
    assert flipped_kumar["both_wins"] == 12 and flipped_kumar["matches"] == 35
    assert crowd_after is not None and crowd_after["wins"] == crowd_before["wins"]
    assert crowd_after["id"] == crowd_id
    adi_history = history_for(adi_id)
    assert len(adi_history) == 10
    assert adi_history[0]["match_id"] == "OLD8:OLD8"
    flipped_row = next(row for row in adi_history if row["match_id"] == "5BC9XL:5BC9XL")
    earlier_row = next(row for row in history_for(adi_id, limit=20) if row["match_id"] == "K3BC2C:K3BC2C")
    assert flipped_row["outcome"] == "win" and int(flipped_row["both_win"]) == 1
    assert flipped_row["opponent_average_power"] == 68.0
    assert earlier_row["outcome"] == "win" and int(earlier_row["both_win"]) == 0
    persist_hall()
    os.environ.pop("HALL_RESTORE", None)

    from app.auth import weekly_cup, walkout_banners
    from app.store import add_friend, friends_for, record_history

    add_friend(adi_id, kumar_id)
    assert kumar_id in friends_for(adi_id)
    assert adi_id in friends_for(kumar_id)
    record_history(adi_id, "CUP1:CUP1", "Rival", "win", True, 70, "online", True)
    record_history(kumar_id, "CUP2:CUP2", "Rival", "win", False, 80, "online", True)
    cup = weekly_cup()
    assert cup["formula"].startswith("wins")
    cup_ids = [row["id"] for row in cup["rows"]]
    assert adi_id in cup_ids and kumar_id in cup_ids
    adi_cup = next(row for row in cup["rows"] if row["id"] == adi_id)
    kumar_cup = next(row for row in cup["rows"] if row["id"] == kumar_id)
    if adi_cup["wins"] == kumar_cup["wins"]:
        assert cup_ids.index(adi_id) < cup_ids.index(kumar_id) or adi_cup["bothWins"] >= kumar_cup["bothWins"]
    banners = walkout_banners(adi_id)
    assert "Undefeated" in banners or "Hall Sovereign" in banners

    print("roster", len(roster))
    print("room", code)
    print("headline", verdict.headline)
    print("ok")


if __name__ == "__main__":
    main()
