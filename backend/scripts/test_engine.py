from app.engine import STORE, autofill, place_bid, public_players, resolve_choice
from app.pack import draw_balanced_pack
from app.roster import load_roster
from app.verdict import build_verdict

BANNED = {"eternity", "living-tribunal", "one-above-all", "infinity", "death"}
REQUIRED = {"emperor-doom", "franklin-richards", "strange-supreme", "beyonder", "doctor-doom"}


def finish_match(match) -> None:
    while match.phase != "complete":
        if match.phase == "auto_fill":
            autofill(match)
            continue
        if match.phase == "awaiting_choice":
            resolve_choice(match, match.toss_winner, "take")
            continue
        hero_power = match.pack[match.index].power
        p1_cash = match.players["p1"].cash
        p2_cash = match.players["p2"].cash
        bid1 = min(p1_cash, 8 if hero_power < 50 else 18)
        bid2 = min(p2_cash, 5 if hero_power < 50 else 12)
        place_bid(match, "p1", bid1)
        place_bid(match, "p2", bid2)


def main() -> None:
    roster = load_roster()
    ids = {hero.id for hero in roster}
    assert len(roster) >= 50
    assert ids.isdisjoint(BANNED)
    assert REQUIRED <= ids
    assert all(hero.imageUrl for hero in roster)

    pack = draw_balanced_pack()
    assert len(pack) == 10
    tiers = {hero.tier for hero in pack}
    assert "street" in tiers and "hero" in tiers

    match = STORE.create("Tony", "Steve")
    place_bid(match, "p1", 0)
    place_bid(match, "p2", 0)
    assert match.phase == "awaiting_choice"
    winner = match.toss_winner
    assert winner in ("p1", "p2")
    resolve_choice(match, winner, "assign")
    finish_match(match)
    assert len(match.players["p1"].team) == 5
    assert len(match.players["p2"].team) == 5

    verdict = build_verdict(match, public_players(match))
    assert verdict.reasons

    cap_match = STORE.create("Reed", "Doom")
    while len(cap_match.players["p1"].team) < 5:
        assert cap_match.phase == "bidding"
        place_bid(cap_match, "p1", min(cap_match.players["p1"].cash, 12))
        place_bid(cap_match, "p2", 0)
    assert cap_match.phase == "auto_fill"
    finish_match(cap_match)
    assert len(cap_match.players["p1"].team) == 5
    assert len(cap_match.players["p2"].team) == 5
    assert all(slot.method == "roster_full" for slot in cap_match.players["p2"].team)

    print("roster", len(roster))
    print("pack", [h.name for h in pack])
    print("headline", verdict.headline)
    print("averages", verdict.averages)
    print("ok")


if __name__ == "__main__":
    main()
