from app.engine import assign_remaining, continue_round, new_match, place_bid, revealed_players, resolve_choice, to_state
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
    assert len(roster) >= 50
    assert ids.isdisjoint(BANNED)
    assert REQUIRED <= ids
    assert all(hero.imageUrl for hero in roster)

    pack = draw_balanced_pack()
    assert len(pack) == 10
    hidden = to_state(new_match("TEST01", "Tony", "Steve"))
    assert hidden.currentHero is not None
    assert hidden.currentHero.power is None
    assert hidden.currentHero.tier is None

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

    print("roster", len(roster))
    print("room", code)
    print("headline", verdict.headline)
    print("ok")


if __name__ == "__main__":
    main()
