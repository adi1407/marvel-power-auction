"""Retry missing Wikipedia images with slower requests and fallbacks."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = {h["id"]: h for h in json.loads((ROOT / "data" / "roster_seed.json").read_text(encoding="utf-8"))}
CHARS = ROOT / "data" / "characters.json"
UA = "MarvelPowerAuction/1.0 (educational fan project; contact: local)"

FALLBACKS = {
    "okoye": ["Okoye"],
    "moon-knight": ["Moon_Knight"],
    "captain-america": ["Captain_America_(Marvel_Comics)", "Steve_Rogers"],
    "vision": ["Vision_(Marvel_Comics)", "Vision_(Marvel_Cinematic_Universe)"],
    "namor": ["Namor", "Namor_the_Sub-Mariner"],
    "storm": ["Storm_(Marvel_Comics)"],
    "jean-grey": ["Jean_Grey"],
    "hela": ["Hela_(character)", "Hela_(comics)"],
    "kang": ["Kang_the_Conqueror"],
    "adam-warlock": ["Adam_Warlock"],
    "ego": ["Ego_the_Living_Planet"],
    "dormammu": ["Dormammu"],
    "galactus": ["Galactus"],
    "beyonder": ["Beyonder"],
    "eternity": ["Eternity_(Marvel_Comics)", "Eternity_(character)"],
}


def fetch_summary(title: str) -> dict:
    encoded = urllib.parse.quote(title, safe="()_,.'")
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_image(summary: dict) -> str | None:
    if summary.get("type") == "disambiguation":
        return None
    original = (summary.get("originalimage") or {}).get("source")
    thumb = (summary.get("thumbnail") or {}).get("source")
    return original or thumb


def resolve(hero_id: str) -> str | None:
    titles = [SEED[hero_id]["wikiTitle"], *FALLBACKS.get(hero_id, [])]
    seen: set[str] = set()
    for title in titles:
        if title in seen:
            continue
        seen.add(title)
        for attempt in range(5):
            try:
                summary = fetch_summary(title)
                image = pick_image(summary)
                print(f"{hero_id} {title} type={summary.get('type')} image={bool(image)}")
                if image:
                    return image
                break
            except urllib.error.HTTPError as exc:
                wait = 2.5 * (attempt + 1)
                print(f"HTTP {exc.code} {hero_id} {title}, sleep {wait}")
                time.sleep(wait)
            except Exception as exc:  # noqa: BLE001
                print(f"ERR {hero_id} {exc}")
                time.sleep(2)
        time.sleep(1.1)
    return None


def main() -> None:
    roster = json.loads(CHARS.read_text(encoding="utf-8"))
    missing = []
    for hero in roster:
        if hero.get("imageUrl"):
            continue
        image = resolve(hero["id"])
        if image:
            hero["imageUrl"] = image
            print(f"FIXED {hero['id']}")
        else:
            missing.append(hero["id"])
            print(f"STILL MISSING {hero['id']}")
        time.sleep(1.2)
    CHARS.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("remaining", missing)


if __name__ == "__main__":
    main()
