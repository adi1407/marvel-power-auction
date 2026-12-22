"""Fill empty roster portraits from Wikipedia pageimages and Commons search."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

CHARS = Path(__file__).resolve().parents[1] / "data" / "characters.json"
UA = "MarvelPowerAuction/1.0 (educational fan project; contact: local)"

QUERIES = {
    "mad-jim-jaspers": ["Mad Jim Jaspers", "Jim Jaspers Marvel"],
    "hyperion": ["Hyperion Marvel Comics", "Hyperion Squadron Supreme"],
    "gorr": ["Gorr the God Butcher", "Gorr Marvel"],
    "hercules": ["Hercules Marvel Comics", "Hercules Prince of Power"],
    "elektra": ["Elektra Natchios", "Elektra Marvel Comics"],
    "happy-hogan": ["Happy Hogan Marvel", "Happy Hogan MCU"],
    "white-tiger": ["White Tiger Ava Ayala", "Ava Ayala Marvel"],
    "cloak": ["Cloak Tyrone Johnson", "Cloak Marvel Comics"],
    "dagger": ["Dagger Tandy Bowen", "Dagger Marvel Comics"],
    "thena": ["Thena Marvel", "Thena Eternals"],
    "agatha": ["Agatha Harkness", "Agatha Harkness Marvel"],
    "red-hulk": ["Red Hulk Marvel", "Thunderbolt Ross Red Hulk"],
    "abomination": ["Abomination Marvel", "Emil Blonsky"],
    "tiamut": ["Tiamut Celestial", "Tiamut Marvel"],
    "chthon": ["Chthon Marvel", "Chthon Elder God"],
    "zom": ["Zom Marvel Comics", "Zom demon Marvel"],
    "chaos-king": ["Amatsu-Mikaboshi", "Chaos King Marvel"],
    "the-void": ["The Void Sentry Marvel", "Void Marvel Comics"],
}

TITLES = {
    "mad-jim-jaspers": ["Mad_Jim_Jaspers", "Jaspers_Warp"],
    "hyperion": ["Hyperion_(comics)", "Hyperion_(Marvel_Comics)", "Hyperion_(character)"],
    "gorr": ["Gorr_the_God_Butcher", "Gorr_(comics)"],
    "hercules": ["Hercules_(Marvel_Comics)", "Hercules_(comics)"],
    "elektra": ["Elektra_(character)", "Elektra_Natchios"],
    "happy-hogan": ["Happy_Hogan", "Happy_Hogan_(Marvel_Cinematic_Universe)"],
    "white-tiger": ["White_Tiger_(Ava_Ayala)", "Ava_Ayala"],
    "cloak": ["Cloak_and_Dagger_(characters)", "Tyrone_Johnson", "Cloak_and_Dagger"],
    "dagger": ["Cloak_and_Dagger_(characters)", "Tandy_Bowen", "Dagger_(character)"],
    "thena": ["Thena", "Thena_(Marvel_Cinematic_Universe)"],
    "agatha": ["Agatha_Harkness", "Agatha_Harkness_(Marvel_Cinematic_Universe)"],
    "red-hulk": ["Red_Hulk", "Thunderbolt_Ross"],
    "abomination": ["Abomination_(character)", "Abomination_(comics)", "Emil_Blonsky"],
    "tiamut": ["Tiamut_the_Communicator", "Tiamut", "Celestial_(comics)"],
    "chthon": ["Chthon_(Marvel_Comics)", "Chthon"],
    "zom": ["Zom_(comics)", "Zom"],
    "chaos-king": ["Amatsu-Mikaboshi", "Chaos_King"],
    "the-void": ["Void_(comics)", "The_Void_(comics)", "Sentry_(Robert_Reynolds)"],
}


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def wiki_pageimage(title: str) -> str:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "pageimages",
            "piprop": "original|thumbnail",
            "pithumbsize": 800,
            "format": "json",
            "redirects": 1,
        }
    )
    data = get_json(f"https://en.wikipedia.org/w/api.php?{params}")
    pages = (data.get("query") or {}).get("pages") or {}
    for page in pages.values():
        original = (page.get("original") or {}).get("source")
        thumb = (page.get("thumbnail") or {}).get("source")
        image = original or thumb
        if image:
            return image.split("?", 1)[0]
    return ""


def commons_search(query: str) -> str:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 6,
            "gsrlimit": 8,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 800,
            "format": "json",
        }
    )
    data = get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = (data.get("query") or {}).get("pages") or {}
    ranked = sorted(pages.values(), key=lambda page: page.get("index", 99))
    for page in ranked:
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        mime = infos[0].get("mime", "")
        if not mime.startswith("image/"):
            continue
        url = infos[0].get("thumburl") or infos[0].get("url")
        if url:
            return url.split("?", 1)[0]
    return ""


def resolve(hero_id: str) -> str:
    for title in TITLES.get(hero_id, []):
        try:
            image = wiki_pageimage(title)
            print(f"wiki {hero_id} {title} -> {bool(image)}")
            if image:
                return image
        except Exception as exc:  # noqa: BLE001
            print(f"wiki ERR {hero_id} {title} {exc}")
        time.sleep(0.8)
    for query in QUERIES.get(hero_id, []):
        try:
            image = commons_search(query)
            print(f"commons {hero_id} {query} -> {bool(image)}")
            if image:
                return image
        except Exception as exc:  # noqa: BLE001
            print(f"commons ERR {hero_id} {query} {exc}")
        time.sleep(0.8)
    return ""


def main() -> None:
    roster = json.loads(CHARS.read_text(encoding="utf-8"))
    missing = []
    for hero in roster:
        if hero.get("imageUrl"):
            continue
        image = resolve(hero["id"])
        if image:
            hero["imageUrl"] = image
            print("FIXED", hero["id"], image)
        else:
            missing.append(hero["id"])
            print("STILL MISSING", hero["id"])
        time.sleep(0.6)
    CHARS.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("remaining", missing)


if __name__ == "__main__":
    main()
