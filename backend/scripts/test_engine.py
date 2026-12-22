from app.engine import (
    adi_player,
    assign_remaining,
    champion_is_adi,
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
from app.rooms import ROOMS
from app.roster import load_roster
from app.verdict import build_verdict

BANNED = {"eternity", "living-tribunal", "one-above-all", "infinity", "death"}
REQUIRED = {"emperor-doom", "franklin-richards", "strange-supreme", "beyonder", "doctor-doom"}


def finish_match(match) -> None:
    while match.phase != "complete":
        if match.phase == "reveal":
            continue_round(match)
            continue
        if match.phase == "roster_fill":
            assign_remaining(match)
            continue
        if match.phase == "awaiting_choice":
            resolve_choice(match, match.toss_winner, "take")
            continue
        place_bid(match, "p1", min(match.players["p1"].cash, 12))
        place_bid(match, "p2", 0)


def main() -> None:
    roster = load_roster()
    ids = {hero.id for hero in roster}
    assert len(roster) >= 159
    assert ids.isdisjoint(BANNED)
    assert REQUIRED <= ids
    assert all(hero.imageUrl for hero in roster)

    pack = draw_balanced_pack()
    assert len(pack) == 10
    hidden = to_state(new_match("TEST01", "Tony", "Steve"))
    assert hidden.currentHero is not None
    assert hidden.currentHero.power is None
    assert hidden.currentHero.tier is None

    assert champion_is_adi("Adi")
    assert champion_is_adi("ADI")
    assert champion_is_adi("adi")
    assert champion_is_adi("aDi")
    assert champion_is_adi(" Adi ")
    assert champion_is_adi("A.D.I.")
    assert champion_is_adi("Adi Kumar")
    assert not champion_is_adi("Aditya")
    assert not champion_is_adi("Nadia")
    assert not champion_is_adi("Tony")

    for label in ("Adi", "ADI", "adi", "aDi"):
        pass_match = new_match(f"ADI-PASS-{label}", label, "Steve")
        place_bid(pass_match, "p1", 0)
        place_bid(pass_match, "p2", 0)
        assert pass_match.phase == "awaiting_toss"
        assert pass_match.toss_winner is None
        assert pass_match.toss_reason == "both_pass"
        assert adi_player(pass_match) == "p1"
        decide_toss(pass_match, "p2")
        assert pass_match.phase == "awaiting_choice"
        assert pass_match.toss_winner == "p2"

        rival_first = new_match(f"ADI-PASS-P2-{label}", "Steve", label)
        place_bid(rival_first, "p1", 0)
        place_bid(rival_first, "p2", 0)
        assert rival_first.phase == "awaiting_toss"
        assert adi_player(rival_first) == "p2"
        decide_toss(rival_first, "p1")
        assert rival_first.toss_winner == "p1"

        tie_match = new_match(f"ADI-TIE-{label}", "Steve", label)
        place_bid(tie_match, "p1", 7)
        place_bid(tie_match, "p2", 7)
        assert tie_match.phase == "awaiting_toss"
        assert tie_match.toss_reason == "tie_toss"
        decide_toss(tie_match, "p1")
        assert tie_match.last_round is not None
        assert tie_match.last_round.method == "tie_toss"
        assert tie_match.last_round.winner == "p1"
        assert tie_match.players["p1"].team[-1].character.id == tie_match.pack[0].id

    fair = new_match("FAIR-TOSS", "Tony", "Steve")
    fair.rng.choice = lambda _players: "p2"  # type: ignore[method-assign]
    assert choose_toss(fair) == "p2"
    adi_present = new_match("ADI-CALL", "Tony", "aDi")
    place_bid(adi_present, "p1", 0)
    place_bid(adi_present, "p2", 0)
    assert adi_present.phase == "awaiting_toss"
    assert adi_present.toss_winner is None

    match = new_match("TEST02", "Tony", "Steve")
    place_bid(match, "p1", 0)
    place_bid(match, "p2", 0)
    assert match.phase == "awaiting_choice"
    winner = match.toss_winner
    assert winner in ("p1", "p2")
    resolve_choice(match, winner, "assign")
    assert match.phase == "reveal"
    finish_match(match)
    assert len(match.players["p1"].team) == 5
    assert len(match.players["p2"].team) == 5
    verdict = build_verdict(match, revealed_players(match))
    assert verdict.reasons
    assert verdict.players[0].team[0].character.power

    local = ROOMS.create("local", "Tony", "Steve")
    assert local.room.status == "lobby"
    assert local.room.match is None
    assert local.room.players[1].filled is True
    started_local = ROOMS.start(local.room.code, local.token)
    assert started_local.match is not None
    assert started_local.match.currentHero is not None
    assert started_local.match.currentHero.power is None

    host = ROOMS.create("online", "Shuri", None)
    code = host.room.code
    try:
        ROOMS.join(code, "Okoye", "player")
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(exc) from exc
    for index in range(3):
        ROOMS.join(code, f"Watcher {index}", "spectator")
    try:
        ROOMS.join(code, "Extra", "spectator")
        raise AssertionError("fourth spectator should be rejected")
    except Exception as exc:
        assert "three spectators" in str(exc)
    try:
        ROOMS.join(code, "Late hero", "player")
        raise AssertionError("third player should be rejected")
    except Exception as exc:
        assert "champion seats" in str(exc).lower() or "Player seats" in str(exc) or "champion" in str(exc).lower()

    started = ROOMS.start(code, host.token)
    assert started.match is not None
    assert started.match.currentHero is not None
    assert started.match.currentHero.power is None

    adi_local = ROOMS.create("local", "ADI", "Steve")
    adi_local_started = ROOMS.start(adi_local.room.code, adi_local.token)
    assert adi_local_started.match is not None
    assert adi_local_started.match.currentHero is not None
    assert adi_local_started.match.currentHero.power is not None
    assert adi_local_started.match.ratingsRevealed is True

    adi_host = ROOMS.create("online", "aDi", None)
    adi_code = adi_host.room.code
    rival = ROOMS.join(adi_code, "Steve", "player")
    watcher = ROOMS.join(adi_code, "Watcher", "spectator")
    adi_started = ROOMS.start(adi_code, adi_host.token)
    rival_view = ROOMS.view(ROOMS.get(adi_code), rival.token)
    watcher_view = ROOMS.view(ROOMS.get(adi_code), watcher.token)
    assert adi_started.match is not None
    assert adi_started.match.currentHero is not None
    assert adi_started.match.currentHero.power is not None
    assert rival_view.match is not None and rival_view.match.currentHero is not None
    assert rival_view.match.currentHero.power is None
    assert watcher_view.match is not None and watcher_view.match.currentHero is not None
    assert watcher_view.match.currentHero.power is None

    call_room = ROOMS.create("online", "Adi", None)
    call_code = call_room.room.code
    call_rival = ROOMS.join(call_code, "Steve", "player")
    ROOMS.start(call_code, call_room.token)
    ROOMS.bid(call_code, call_room.token, 0, None)
    pending = ROOMS.bid(call_code, call_rival.token, 0, None)
    assert pending.match is not None
    assert pending.match.phase == "awaiting_toss"
    try:
        ROOMS.decide_toss(call_code, call_rival.token, "p2", None)
        raise AssertionError("rival should not call Adi's toss")
    except Exception as exc:  # noqa: BLE001
        assert "Adi" in str(exc)
    called = ROOMS.decide_toss(call_code, call_room.token, "p2", None)
    assert called.match is not None
    assert called.match.phase == "awaiting_choice"
    assert called.match.tossWinner == "p2"

    print("roster", len(roster))
    print("room", code)
    print("headline", verdict.headline)
    print("ok")


if __name__ == "__main__":
    main()
