from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "characters.json"


class HeroForm(BaseModel):
    id: str
    name: str
    power: int = Field(ge=1, le=100)
    tier: str
    abilities: list[str]
    blurb: str
    imageUrl: str | None = None


class Character(BaseModel):
    id: str
    name: str
    alias: str
    continuity: str
    power: int = Field(ge=1, le=100)
    tier: str
    abilities: list[str]
    blurb: str
    imageUrl: str
    forms: list[HeroForm] = Field(default_factory=list)
    formId: str | None = None
    formName: str | None = None
    formAbilities: list[str] | None = None
    formBlurb: str | None = None
    baseAbilities: list[str] | None = None
    baseBlurb: str | None = None


def _median(values: list[int]) -> int:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return round((ordered[mid - 1] + ordered[mid]) / 2)


def _tier_for(power: int) -> str:
    if power >= 85:
        return "cosmic"
    if power >= 65:
        return "elite"
    if power >= 35:
        return "hero"
    return "street"


def _with_forms(hero: Character) -> Character:
    forms = hero.forms or [
        HeroForm(
            id=f"{hero.id}-base",
            name=hero.name,
            power=hero.power,
            tier=hero.tier,
            abilities=hero.abilities,
            blurb=hero.blurb,
            imageUrl=hero.imageUrl,
        )
    ]
    median = _median([form.power for form in forms])
    return hero.model_copy(
        update={
            "forms": forms,
            "power": median,
            "baseAbilities": hero.abilities,
            "baseBlurb": hero.blurb,
        }
    )


@lru_cache(maxsize=1)
def load_roster() -> list[Character]:
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    roster = [_with_forms(Character.model_validate(item)) for item in raw]
    if len(roster) < 50:
        raise RuntimeError("Roster must contain at least 50 characters")
    return roster


def roster_by_id() -> dict[str, Character]:
    return {hero.id: hero for hero in load_roster()}


def materialize(hero: Character, form: HeroForm) -> Character:
    return hero.model_copy(
        update={
            "power": form.power,
            "tier": form.tier,
            "formId": form.id,
            "formName": form.name,
            "formAbilities": form.abilities,
            "formBlurb": form.blurb,
            "imageUrl": form.imageUrl or hero.imageUrl,
            "baseAbilities": hero.baseAbilities or hero.abilities,
            "baseBlurb": hero.baseBlurb or hero.blurb,
        }
    )
