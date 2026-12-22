"""Add new roster entries and fetch Wikipedia portraits."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHARS = ROOT / "data" / "characters.json"
UA = "MarvelPowerAuction/1.0 (educational fan project)"

REMOVE = {"eternity", "living-tribunal"}

NEW = [
    {"id": "emperor-doom", "name": "Emperor Doom", "alias": "God Emperor", "continuity": "Comics", "power": 97, "tier": "cosmic", "abilities": ["Battleworld rule", "Stolen Beyonder power", "Reality command"], "blurb": "Doom on a throne built from a stolen multiverse.", "wikiTitle": "Doctor_Doom"},
    {"id": "doctor-doom", "name": "Doctor Doom", "alias": "Victor von Doom", "continuity": "Comics", "power": 79, "tier": "elite", "abilities": ["Armor", "Sorcery", "Genius intellect"], "blurb": "Science and magic in one iron mask.", "wikiTitle": "Doctor_Doom"},
    {"id": "strange-supreme", "name": "Strange Supreme", "alias": "Dark Strange", "continuity": "Comics", "power": 92, "tier": "cosmic", "abilities": ["Absorbed mystic beings", "Forbidden spells", "Reality tears"], "blurb": "A Sorcerer who swallowed monsters to save what he loved.", "wikiTitle": "Doctor_Strange"},
    {"id": "knull", "name": "Knull", "alias": "King in Black", "continuity": "Comics", "power": 90, "tier": "cosmic", "abilities": ["Living abyss", "Symbiote command", "All-Black necrosword"], "blurb": "The god who forged the dark that Venom wears.", "wikiTitle": "Knull"},
    {"id": "onslaught", "name": "Onslaught", "alias": "Psionic entity", "continuity": "Comics", "power": 89, "tier": "cosmic", "abilities": ["Telepathy", "Magnetism", "Armor of rage"], "blurb": "Xavier and Magneto's worst thoughts given a body.", "wikiTitle": "Onslaught_(Marvel_Comics)"},
    {"id": "proteus", "name": "Proteus", "alias": "Kevin MacTaggert", "continuity": "Comics", "power": 87, "tier": "cosmic", "abilities": ["Reality warping", "Possession", "Energy body"], "blurb": "A mutant who treats the world like wet clay.", "wikiTitle": "Proteus_(Marvel_Comics)"},
    {"id": "legion", "name": "Legion", "alias": "David Haller", "continuity": "Comics", "power": 86, "tier": "cosmic", "abilities": ["Omega personalities", "Telepathy", "Time fracture"], "blurb": "A thousand minds, and any one of them can break history.", "wikiTitle": "Legion_(Marvel_Comics)"},
    {"id": "mad-jim-jaspers", "name": "Mad Jim Jaspers", "alias": "Jaspers warp", "continuity": "Comics", "power": 91, "tier": "cosmic", "abilities": ["Reality warp", "Madness field", "Matter rewrite"], "blurb": "A smile that unmakes physics.", "wikiTitle": "Mad_Jim_Jaspers"},
    {"id": "mephisto", "name": "Mephisto", "alias": "Lord of lies", "continuity": "Comics", "power": 88, "tier": "cosmic", "abilities": ["Hell lordship", "Soul contracts", "Illusion"], "blurb": "He does not need to punch. He needs you to sign.", "wikiTitle": "Mephisto_(Marvel_Comics)"},
    {"id": "korvac", "name": "Korvac", "alias": "Michael", "continuity": "Comics", "power": 90, "tier": "cosmic", "abilities": ["Power Cosmic siphon", "Energy form", "Godhood bid"], "blurb": "A man who drank the Power Cosmic and reached for godhood.", "wikiTitle": "Korvac"},
    {"id": "arishem", "name": "Arishem", "alias": "The Judge", "continuity": "MCU", "power": 88, "tier": "cosmic", "abilities": ["Celestial scale", "World judgment", "Cosmic energy"], "blurb": "A Celestial whose verdict can hatch or end a planet.", "wikiTitle": "Arishem"},
    {"id": "black-bolt", "name": "Black Bolt", "alias": "King of the Inhumans", "continuity": "Comics", "power": 79, "tier": "elite", "abilities": ["Quasi-sonic voice", "Electron control", "Flight"], "blurb": "A whisper from him can level a skyline.", "wikiTitle": "Black_Bolt"},
    {"id": "blue-marvel", "name": "Blue Marvel", "alias": "Adam Brashear", "continuity": "Comics", "power": 81, "tier": "elite", "abilities": ["Antimatter strength", "Flight", "Energy projection"], "blurb": "A living reactor with a scientist's restraint.", "wikiTitle": "Blue_Marvel"},
    {"id": "hyperion", "name": "Hyperion", "alias": "Squadron powerhouse", "continuity": "Comics", "power": 80, "tier": "elite", "abilities": ["Solar strength", "Atomic vision", "Flight"], "blurb": "Sun-fed strength aimed like a weapon.", "wikiTitle": "Hyperion_(comics)"},
    {"id": "gladiator", "name": "Gladiator", "alias": "Kallark", "continuity": "Comics", "power": 82, "tier": "elite", "abilities": ["Confidence-based power", "Heat vision", "Flight"], "blurb": "The more he believes, the harder the universe hits back through him.", "wikiTitle": "Gladiator_(Kallark)"},
    {"id": "wiccan", "name": "Wiccan", "alias": "Billy Kaplan", "continuity": "Comics", "power": 84, "tier": "elite", "abilities": ["Reality magic", "Lightning", "Flight"], "blurb": "A young mage whose spells rewrite the room.", "wikiTitle": "Wiccan_(character)"},
    {"id": "gorr", "name": "Gorr", "alias": "God Butcher", "continuity": "MCU", "power": 77, "tier": "elite", "abilities": ["Necrosword", "Shadow constructs", "God hunt"], "blurb": "A mortal who made a career of killing gods.", "wikiTitle": "Gorr_(comics)"},
    {"id": "hercules", "name": "Hercules", "alias": "Prince of Power", "continuity": "Comics", "power": 72, "tier": "elite", "abilities": ["Olympian strength", "Durability", "Immortal stamina"], "blurb": "Old myth with a modern bar fight.", "wikiTitle": "Hercules_(Marvel_Comics)"},
    {"id": "magik", "name": "Magik", "alias": "Illyana Rasputin", "continuity": "Comics", "power": 70, "tier": "elite", "abilities": ["Soulsword", "Limbo portals", "Dark magic"], "blurb": "A stepping disc, a soulsword, and no patience.", "wikiTitle": "Magik"},
    {"id": "juggernaut", "name": "Juggernaut", "alias": "Cain Marko", "continuity": "Comics", "power": 68, "tier": "elite", "abilities": ["Unstoppable momentum", "Cyitorak power", "Durability"], "blurb": "Once he starts, the wall is a suggestion.", "wikiTitle": "Juggernaut_(character)"},
    {"id": "human-torch", "name": "Human Torch", "alias": "Johnny Storm", "continuity": "Comics", "power": 64, "tier": "elite", "abilities": ["Flame form", "Flight", "Nova burst"], "blurb": "Flame on, and the sky belongs to him.", "wikiTitle": "Human_Torch"},
    {"id": "invisible-woman", "name": "Invisible Woman", "alias": "Sue Storm", "continuity": "Comics", "power": 63, "tier": "elite", "abilities": ["Invisibility", "Force fields", "Light bend"], "blurb": "The quietest member of the Fantastic Four, and often the strongest.", "wikiTitle": "Invisible_Woman"},
    {"id": "nova", "name": "Nova", "alias": "Richard Rider", "continuity": "Comics", "power": 62, "tier": "elite", "abilities": ["Nova Force", "Flight", "Worldmind"], "blurb": "A human wearing the power of a corps.", "wikiTitle": "Nova_(Richard_Rider)"},
    {"id": "emma-frost", "name": "Emma Frost", "alias": "White Queen", "continuity": "Comics", "power": 66, "tier": "elite", "abilities": ["Telepathy", "Diamond form", "Psychic knives"], "blurb": "A mind like a scalpel, a body like diamond.", "wikiTitle": "Emma_Frost"},
    {"id": "thing", "name": "Thing", "alias": "Ben Grimm", "continuity": "Comics", "power": 60, "tier": "hero", "abilities": ["Rock hide", "Super strength", "Endurance"], "blurb": "Clobberin' time is not a metaphor.", "wikiTitle": "Thing_(Marvel_Comics)"},
    {"id": "mister-fantastic", "name": "Mister Fantastic", "alias": "Reed Richards", "continuity": "Comics", "power": 56, "tier": "hero", "abilities": ["Elasticity", "Genius intellect", "Invention"], "blurb": "The smartest man in the room, stretched across it.", "wikiTitle": "Mister_Fantastic"},
    {"id": "carnage", "name": "Carnage", "alias": "Cletus Kasady", "continuity": "Comics", "power": 60, "tier": "hero", "abilities": ["Symbiote blades", "Shapeshift", "Regeneration"], "blurb": "A red tide with a smile.", "wikiTitle": "Carnage_(character)"},
    {"id": "colossus", "name": "Colossus", "alias": "Piotr Rasputin", "continuity": "Comics", "power": 58, "tier": "hero", "abilities": ["Organic steel", "Super strength", "Durability"], "blurb": "A gentle giant plated in living metal.", "wikiTitle": "Colossus_(character)"},
    {"id": "venom", "name": "Venom", "alias": "Eddie Brock", "continuity": "Comics", "power": 55, "tier": "hero", "abilities": ["Symbiote strength", "Tendrils", "Camouflage"], "blurb": "We are Venom, and the street remembers.", "wikiTitle": "Venom_(character)"},
    {"id": "quicksilver", "name": "Quicksilver", "alias": "Pietro Maximoff", "continuity": "MCU", "power": 54, "tier": "hero", "abilities": ["Super speed", "Reflexes", "Hit and run"], "blurb": "The fight is over before most people see it start.", "wikiTitle": "Quicksilver_(Marvel_Comics)"},
    {"id": "gambit", "name": "Gambit", "alias": "Remy LeBeau", "continuity": "Comics", "power": 52, "tier": "hero", "abilities": ["Kinetic cards", "Staff fighting", "Charm"], "blurb": "A charged card is all the artillery he needs.", "wikiTitle": "Gambit_(Marvel_Comics)"},
    {"id": "deadpool", "name": "Deadpool", "alias": "Wade Wilson", "continuity": "Comics", "power": 48, "tier": "hero", "abilities": ["Healing factor", "Weapons", "Unpredictability"], "blurb": "He will not stay down, and he will not stay quiet.", "wikiTitle": "Deadpool"},
    {"id": "iron-fist", "name": "Iron Fist", "alias": "Danny Rand", "continuity": "MCU", "power": 47, "tier": "hero", "abilities": ["Chi punch", "Martial arts", "Focus"], "blurb": "One focused strike, and the door is gone.", "wikiTitle": "Iron_Fist_(character)"},
    {"id": "green-goblin", "name": "Green Goblin", "alias": "Norman Osborn", "continuity": "MCU", "power": 46, "tier": "hero", "abilities": ["Goblin serum", "Glider", "Pumpkin bombs"], "blurb": "A genius who chose the mask.", "wikiTitle": "Green_Goblin"},
    {"id": "luke-cage", "name": "Luke Cage", "alias": "Power Man", "continuity": "MCU", "power": 45, "tier": "hero", "abilities": ["Unbreakable skin", "Super strength", "Street toughness"], "blurb": "Bullets bounce. He does not.", "wikiTitle": "Luke_Cage"},
    {"id": "killmonger", "name": "Killmonger", "alias": "Erik Stevens", "continuity": "MCU", "power": 44, "tier": "hero", "abilities": ["Black ops skill", "Tactics", "Close combat"], "blurb": "A challenger who learned war before he learned the throne.", "wikiTitle": "Erik_Killmonger"},
    {"id": "doctor-octopus", "name": "Doctor Octopus", "alias": "Otto Octavius", "continuity": "MCU", "power": 42, "tier": "hero", "abilities": ["Mechanical arms", "Genius", "Grapple"], "blurb": "Four extra limbs and a mind that never clocks out.", "wikiTitle": "Doctor_Octopus"},
    {"id": "shuri", "name": "Shuri", "alias": "Black Panther", "continuity": "MCU", "power": 41, "tier": "hero", "abilities": ["Wakandan tech", "Panther suit", "Inventing"], "blurb": "A princess who builds the future and then wears it.", "wikiTitle": "Shuri_(character)"},
    {"id": "elektra", "name": "Elektra", "alias": "Elektra Natchios", "continuity": "Comics", "power": 34, "tier": "street", "abilities": ["Sai", "Assassination", "Stealth"], "blurb": "A whisper of red, then the fight is done.", "wikiTitle": "Elektra_(character)"},
    {"id": "kingpin", "name": "Kingpin", "alias": "Wilson Fisk", "continuity": "Comics", "power": 30, "tier": "street", "abilities": ["Crime empire", "Brute strength", "Intimidation"], "blurb": "No powers. Still the most dangerous man in the room.", "wikiTitle": "Kingpin_(character)"},
]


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
    image = original or thumb
    return image.split("?", 1)[0] if image else None


def resolve_image(title: str) -> str:
    for attempt in range(5):
        try:
            image = pick_image(fetch_summary(title))
            if image:
                return image
            return ""
        except urllib.error.HTTPError as exc:
            wait = 2.0 * (attempt + 1)
            print(f"HTTP {exc.code} {title}, sleep {wait}")
            time.sleep(wait)
        except Exception as exc:  # noqa: BLE001
            print(f"ERR {title} {exc}")
            time.sleep(1.5)
    return ""


def main() -> None:
    roster = [hero for hero in json.loads(CHARS.read_text(encoding="utf-8")) if hero["id"] not in REMOVE]
    existing = {hero["id"] for hero in roster}
    for hero in NEW:
        if hero["id"] in existing:
            continue
        title = hero.pop("wikiTitle")
        image = resolve_image(title)
        hero["imageUrl"] = image
        print(("OK" if image else "MISSING"), hero["id"], title)
        roster.append(hero)
        time.sleep(0.35)
    CHARS.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("count", len(roster), "missing", [h["id"] for h in roster if not h.get("imageUrl")])


if __name__ == "__main__":
    main()
