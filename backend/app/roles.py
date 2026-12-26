from __future__ import annotations

from app.roster import Character

HALL_ROLES = ("Attacker", "Medic", "Guardian", "Scout", "Tactician", "Marksman", "Cosmic")

ROLE_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Medic", ("heal", "healing", "regeneration", "regrowth", "medic")),
    ("Scout", ("espionage", "infiltration", "investigation", "recon", "spider-sense", "radar", "fieldcraft")),
    ("Marksman", ("archery", "precision", "optic", "firearm", "marksmanship")),
    ("Guardian", ("shield", "durability", "vibranium", "royal guard", "armor", "force field")),
    ("Tactician", ("tactics", "leadership", "genius", "telepathy", "mind", "intellect", "sorcery")),
    ("Attacker", ("strength", "combat", "claw", "blade", "rage", "hammer", "lightning", "assassin")),
)


def role_for_hero(hero: Character) -> str:
    blob = " ".join(
        [
            hero.name,
            hero.alias,
            hero.tier or "",
            " ".join(hero.abilities or []),
            " ".join(hero.formAbilities or []),
        ]
    ).lower()
    if (hero.tier or "").lower() == "cosmic" or (hero.power or 0) >= 85:
        return "Cosmic"
    for role, hints in ROLE_HINTS:
        if any(hint.strip().lower() in blob for hint in hints):
            return role
    if (hero.tier or "").lower() == "street":
        return "Scout"
    if (hero.tier or "").lower() == "elite":
        return "Guardian"
    return "Attacker"


def dominant_role(heroes: list[Character]) -> str | None:
    if not heroes:
        return None
    counts: dict[str, int] = {}
    for hero in heroes:
        role = role_for_hero(hero)
        counts[role] = counts.get(role, 0) + 1
    return max(counts, key=lambda role: (counts[role], role))
