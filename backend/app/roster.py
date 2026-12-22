from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "characters.json"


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


@lru_cache(maxsize=1)
def load_roster() -> list[Character]:
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    roster = [Character.model_validate(item) for item in raw]
    if len(roster) < 50:
        raise RuntimeError("Roster must contain at least 50 characters")
    return roster


def roster_by_id() -> dict[str, Character]:
    return {hero.id: hero for hero in load_roster()}
