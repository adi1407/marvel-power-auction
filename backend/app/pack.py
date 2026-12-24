from __future__ import annotations

import random
from collections import defaultdict

from app.roster import Character, load_roster, materialize

PACK_SIZE = 10
TARGET_MIX = {"cosmic": 1, "elite": 3, "hero": 4, "street": 2}
TOTAL_POWER_MIN = 500
TOTAL_POWER_MAX = 640
MIN_SPREAD = 40


def _by_tier(roster: list[Character]) -> dict[str, list[Character]]:
    grouped: dict[str, list[Character]] = defaultdict(list)
    for hero in roster:
        grouped[hero.tier].append(hero)
    return grouped


def roll_form(hero: Character, rng: random.Random) -> Character:
    if not hero.forms:
        return hero
    return materialize(hero, rng.choice(hero.forms))


def _is_balanced(pack: list[Character]) -> bool:
    powers = [hero.power for hero in pack]
    total = sum(powers)
    spread = max(powers) - min(powers)
    return TOTAL_POWER_MIN <= total <= TOTAL_POWER_MAX and spread >= MIN_SPREAD


def draw_balanced_pack(rng: random.Random | None = None) -> list[Character]:
    rng = rng or random.Random()
    grouped = _by_tier(load_roster())
    for _ in range(600):
        pack: list[Character] = []
        for tier, count in TARGET_MIX.items():
            pool = grouped[tier]
            if len(pool) < count:
                raise RuntimeError(f"Not enough {tier} characters to build a pack")
            pack.extend(rng.sample(pool, count))
        if _is_balanced(pack):
            rng.shuffle(pack)
            return [roll_form(hero, rng) for hero in pack]

    # Looser fallback still keeps a mixed draft.
    fallback: list[Character] = []
    fallback.extend(rng.sample(grouped["cosmic"], 1))
    fallback.extend(rng.sample(grouped["elite"], 3))
    fallback.extend(rng.sample(grouped["hero"], 4))
    fallback.extend(rng.sample(grouped["street"], 2))
    rng.shuffle(fallback)
    return [roll_form(hero, rng) for hero in fallback]


def draw_replacement(used_ids: set[str], rng: random.Random | None = None) -> Character | None:
    rng = rng or random.Random()
    pool = [hero for hero in load_roster() if hero.id not in used_ids]
    if not pool:
        return None
    return roll_form(rng.choice(pool), rng)
