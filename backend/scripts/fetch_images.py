"""Fetch Wikipedia thumbnails for the roster seed and write characters.json."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "roster_seed.json"
OUT = ROOT / "data" / "characters.json"
UA = "MarvelPowerAuction/1.0 (fan project; educational)"


def fetch_summary(title: str) -> dict:
    encoded = urllib.parse.quote(title, safe="()_,.'")
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_image(summary: dict) -> str | None:
    original = (summary.get("originalimage") or {}).get("source")
    thumb = (summary.get("thumbnail") or {}).get("source")
    return original or thumb


def main() -> None:
    roster = json.loads(SEED.read_text(encoding="utf-8"))
    missing: list[str] = []
    for hero in roster:
        title = hero.pop("wikiTitle")
        image = None
        for attempt in range(3):
            try:
                summary = fetch_summary(title)
                image = pick_image(summary)
                if summary.get("type") == "disambiguation":
                    print(f"DISAMBIG {hero['id']} -> {title}")
                break
            except urllib.error.HTTPError as exc:
                print(f"HTTP {exc.code} {hero['id']} {title}")
                time.sleep(0.6)
            except Exception as exc:  # noqa: BLE001
                print(f"ERR {hero['id']} {exc}")
                time.sleep(0.6)
        if not image:
            missing.append(hero["id"])
            hero["imageUrl"] = ""
            print(f"MISSING {hero['id']} ({title})")
        else:
            hero["imageUrl"] = image
            print(f"OK {hero['id']}")
        time.sleep(0.12)

    OUT.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(roster)} characters, missing {len(missing)}: {missing}")


if __name__ == "__main__":
    main()
