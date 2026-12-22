"""Append 55 roster entries and fetch Wikipedia portraits."""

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

NEW = [
    {"id": "maria-hill", "name": "Maria Hill", "alias": "Deputy Director", "continuity": "MCU", "power": 19, "tier": "street", "abilities": ["Command", "Firearms", "Intelligence"], "blurb": "A field commander who keeps S.H.I.E.L.D. moving.", "wikiTitle": "Maria_Hill"},
    {"id": "peggy-carter", "name": "Peggy Carter", "alias": "Agent Carter", "continuity": "MCU", "power": 21, "tier": "street", "abilities": ["Espionage", "Marksmanship", "Leadership"], "blurb": "The agent who helped found a new shield for the world.", "wikiTitle": "Peggy_Carter"},
    {"id": "happy-hogan", "name": "Happy Hogan", "alias": "Head of security", "continuity": "MCU", "power": 16, "tier": "street", "abilities": ["Security", "Driving", "Loyalty"], "blurb": "The bodyguard who shows up when the armor is elsewhere.", "wikiTitle": "Happy_Hogan"},
    {"id": "kraven", "name": "Kraven the Hunter", "alias": "Sergei Kravinoff", "continuity": "Comics", "power": 29, "tier": "street", "abilities": ["Hunting", "Enhanced senses", "Traps"], "blurb": "He does not chase prey. He studies it, then ends it.", "wikiTitle": "Kraven_the_Hunter"},
    {"id": "bullseye", "name": "Bullseye", "alias": "Lester", "continuity": "Comics", "power": 28, "tier": "street", "abilities": ["Perfect aim", "Improvised weapons", "Assassin craft"], "blurb": "Anything in his hand is already a killing shot.", "wikiTitle": "Bullseye_(Marvel_Comics)"},
    {"id": "mysterio", "name": "Mysterio", "alias": "Quentin Beck", "continuity": "MCU", "power": 26, "tier": "street", "abilities": ["Illusions", "Drones", "Showmanship"], "blurb": "The fight is real. The battlefield is a lie.", "wikiTitle": "Mysterio"},
    {"id": "vulture", "name": "Vulture", "alias": "Adrian Toomes", "continuity": "MCU", "power": 27, "tier": "street", "abilities": ["Flight harness", "Talons", "Salvage tech"], "blurb": "A scavenger who learned to hunt from the sky.", "wikiTitle": "Vulture_(Marvel_Comics)"},
    {"id": "electro", "name": "Electro", "alias": "Max Dillon", "continuity": "MCU", "power": 33, "tier": "street", "abilities": ["Electric body", "Arc blast", "Grid riding"], "blurb": "A living current with a grudge and a skyline to ride.", "wikiTitle": "Electro_(Marvel_Comics)"},
    {"id": "taskmaster", "name": "Taskmaster", "alias": "Antonia Dreykov", "continuity": "MCU", "power": 35, "tier": "street", "abilities": ["Photo reflexes", "Weapons mastery", "Mimicry"], "blurb": "Watch a fighter once, and the next strike belongs to Taskmaster.", "wikiTitle": "Taskmaster_(character)"},
    {"id": "echo", "name": "Echo", "alias": "Maya Lopez", "continuity": "MCU", "power": 24, "tier": "street", "abilities": ["Perfect mimicry", "Martial arts", "Tracking"], "blurb": "She copies a master's move and makes it her own.", "wikiTitle": "Echo_(Marvel_Comics)"},
    {"id": "crossbones", "name": "Crossbones", "alias": "Brock Rumlow", "continuity": "MCU", "power": 23, "tier": "street", "abilities": ["Black ops", "Explosives", "Close combat"], "blurb": "A soldier who kept fighting after the cause burned down.", "wikiTitle": "Crossbones_(character)"},
    {"id": "white-tiger", "name": "White Tiger", "alias": "Ava Ayala", "continuity": "Comics", "power": 32, "tier": "street", "abilities": ["Tiger amulet", "Agility", "Claws"], "blurb": "An amulet, a roar, and a street that suddenly has a hunter.", "wikiTitle": "White_Tiger_(Ava_Ayala)"},
    {"id": "miles-morales", "name": "Miles Morales", "alias": "Spider-Man", "continuity": "Comics", "power": 51, "tier": "hero", "abilities": ["Venom blast", "Camouflage", "Wall crawl"], "blurb": "A new Spider-Man with a sting nobody sees coming.", "wikiTitle": "Miles_Morales"},
    {"id": "kitty-pryde", "name": "Kitty Pryde", "alias": "Shadowcat", "continuity": "Comics", "power": 49, "tier": "hero", "abilities": ["Phasing", "Lockheed", "Infiltration"], "blurb": "Walls are optional when she decides to walk through them.", "wikiTitle": "Kitty_Pryde"},
    {"id": "psylocke", "name": "Psylocke", "alias": "Betsy Braddock", "continuity": "Comics", "power": 57, "tier": "hero", "abilities": ["Telepathy", "Psychic blade", "Martial arts"], "blurb": "A thought becomes a blade, and the blade finds the mind.", "wikiTitle": "Psylocke"},
    {"id": "x-23", "name": "X-23", "alias": "Laura Kinney", "continuity": "Comics", "power": 59, "tier": "hero", "abilities": ["Adamantium claws", "Healing factor", "Tracking"], "blurb": "A quieter Wolverine, and just as hard to put down.", "wikiTitle": "X-23"},
    {"id": "mystique", "name": "Mystique", "alias": "Raven Darkholme", "continuity": "MCU", "power": 50, "tier": "hero", "abilities": ["Shapeshifting", "Espionage", "Combat"], "blurb": "The face across from you may already be hers.", "wikiTitle": "Mystique_(character)"},
    {"id": "sabretooth", "name": "Sabretooth", "alias": "Victor Creed", "continuity": "Comics", "power": 54, "tier": "hero", "abilities": ["Healing factor", "Claws", "Predator senses"], "blurb": "Wolverine's oldest hunt, still smiling.", "wikiTitle": "Sabretooth_(character)"},
    {"id": "cloak", "name": "Cloak", "alias": "Tyrone Johnson", "continuity": "Comics", "power": 46, "tier": "hero", "abilities": ["Darkforce cloak", "Teleport", "Fear"], "blurb": "Step into the dark, and the fight is already over.", "wikiTitle": "Cloak_(Marvel_Comics)"},
    {"id": "dagger", "name": "Dagger", "alias": "Tandy Bowen", "continuity": "Comics", "power": 44, "tier": "hero", "abilities": ["Light daggers", "Purge", "Healing light"], "blurb": "Light given an edge, thrown with a dancer's timing.", "wikiTitle": "Dagger_(Marvel_Comics)"},
    {"id": "sersi", "name": "Sersi", "alias": "Eternal", "continuity": "MCU", "power": 58, "tier": "hero", "abilities": ["Matter transmutation", "Cosmic energy", "Immortality"], "blurb": "A touch, and stone remembers it used to be something else.", "wikiTitle": "Sersi"},
    {"id": "ikaris", "name": "Ikaris", "alias": "Prime Eternal", "continuity": "MCU", "power": 61, "tier": "hero", "abilities": ["Flight", "Energy beams", "Super strength"], "blurb": "A golden blade of an Eternal, built to finish the mission.", "wikiTitle": "Ikaris"},
    {"id": "thena", "name": "Thena", "alias": "Warrior Eternal", "continuity": "MCU", "power": 60, "tier": "hero", "abilities": ["Weapon constructs", "Combat mastery", "Cosmic energy"], "blurb": "Every weapon she needs is already in her hands.", "wikiTitle": "Thena_(Marvel_Comics)"},
    {"id": "makkari", "name": "Makkari", "alias": "Speed Eternal", "continuity": "MCU", "power": 55, "tier": "hero", "abilities": ["Super speed", "Cosmic stamina", "Recon"], "blurb": "The fight starts, and she has already circled the planet.", "wikiTitle": "Makkari_(comics)"},
    {"id": "gilgamesh", "name": "Gilgamesh", "alias": "Eternal strongman", "continuity": "MCU", "power": 56, "tier": "hero", "abilities": ["Super strength", "Cosmic fists", "Durability"], "blurb": "The Eternal who answers a monster with a punch.", "wikiTitle": "Gilgamesh_(Marvel_Comics)"},
    {"id": "monica-rambeau", "name": "Monica Rambeau", "alias": "Photon", "continuity": "MCU", "power": 53, "tier": "hero", "abilities": ["Energy form", "Flight", "Spectrum shift"], "blurb": "She becomes the wavelength the fight cannot touch.", "wikiTitle": "Monica_Rambeau"},
    {"id": "sif", "name": "Lady Sif", "alias": "Asgardian warrior", "continuity": "MCU", "power": 48, "tier": "hero", "abilities": ["Sword mastery", "Asgardian strength", "Shield wall"], "blurb": "A blade of Asgard that does not wait for thunder.", "wikiTitle": "Sif_(comics)"},
    {"id": "heimdall", "name": "Heimdall", "alias": "Gatekeeper", "continuity": "MCU", "power": 52, "tier": "hero", "abilities": ["All-sight", "Hofund", "Bifrost watch"], "blurb": "He sees the strike before the enemy decides to throw it.", "wikiTitle": "Heimdall_(character)"},
    {"id": "korg", "name": "Korg", "alias": "Kronan warrior", "continuity": "MCU", "power": 40, "tier": "hero", "abilities": ["Rock body", "Strength", "Cheer"], "blurb": "A pile of stone with a surprisingly good attitude.", "wikiTitle": "Korg_(comics)"},
    {"id": "agatha", "name": "Agatha Harkness", "alias": "Witch", "continuity": "MCU", "power": 64, "tier": "hero", "abilities": ["Witchcraft", "Siphon", "Coven lore"], "blurb": "She does not borrow power. She takes the song and keeps it.", "wikiTitle": "Agatha_Harkness"},
    {"id": "cable", "name": "Cable", "alias": "Nathan Summers", "continuity": "Comics", "power": 67, "tier": "elite", "abilities": ["Telekinesis", "Future weapons", "Time travel"], "blurb": "A soldier from tomorrow who brought the war with him.", "wikiTitle": "Cable_(comics)"},
    {"id": "beta-ray-bill", "name": "Beta Ray Bill", "alias": "Korbinite champion", "continuity": "Comics", "power": 74, "tier": "elite", "abilities": ["Stormbreaker", "Thunder", "Flight"], "blurb": "Worthy enough that the hammer chose a second wielder.", "wikiTitle": "Beta_Ray_Bill"},
    {"id": "jane-foster", "name": "Mighty Thor", "alias": "Jane Foster", "continuity": "MCU", "power": 73, "tier": "elite", "abilities": ["Mjolnir", "Lightning", "Flight"], "blurb": "The hammer found a doctor and made her thunder.", "wikiTitle": "Jane_Foster_(Marvel_Cinematic_Universe)"},
    {"id": "red-hulk", "name": "Red Hulk", "alias": "Thunderbolt Ross", "continuity": "Comics", "power": 76, "tier": "elite", "abilities": ["Heat strength", "Radiation", "Rage"], "blurb": "The angrier he gets, the hotter the battlefield becomes.", "wikiTitle": "Red_Hulk"},
    {"id": "maestro", "name": "Maestro", "alias": "Future Hulk", "continuity": "Comics", "power": 78, "tier": "elite", "abilities": ["Genius rage", "Super strength", "Tyrant rule"], "blurb": "Hulk with a century of anger and a throne.", "wikiTitle": "Maestro_(comics)"},
    {"id": "annihilus", "name": "Annihilus", "alias": "Lord of the Negative Zone", "continuity": "Comics", "power": 75, "tier": "elite", "abilities": ["Cosmic control rod", "Swarm command", "Energy blast"], "blurb": "A tyrant who treats galaxies like a nest to conquer.", "wikiTitle": "Annihilus"},
    {"id": "super-skrull", "name": "Super-Skrull", "alias": "Kl'rt", "continuity": "Comics", "power": 70, "tier": "elite", "abilities": ["Fantastic Four powers", "Shapeshift", "Hypnosis"], "blurb": "Four heroes' gifts, worn by one shapeshifting soldier.", "wikiTitle": "Super-Skrull"},
    {"id": "exodus", "name": "Exodus", "alias": "Bennet du Paris", "continuity": "Comics", "power": 77, "tier": "elite", "abilities": ["Telekinesis", "Telepathy", "Energy armor"], "blurb": "A crusader whose faith hits like a psychic storm.", "wikiTitle": "Exodus_(comics)"},
    {"id": "hope-summers", "name": "Hope Summers", "alias": "Mutant messiah", "continuity": "Comics", "power": 72, "tier": "elite", "abilities": ["Power mimicry", "Omega potential", "Leadership"], "blurb": "Stand near a mutant, and their gift becomes hers.", "wikiTitle": "Hope_Summers_(comics)"},
    {"id": "morgan-le-fay", "name": "Morgan le Fay", "alias": "Sorceress", "continuity": "Comics", "power": 74, "tier": "elite", "abilities": ["Dark sorcery", "Immortality", "Illusion"], "blurb": "An old queen who still treats time as a hallway.", "wikiTitle": "Morgan_le_Fay_(Marvel_Comics)"},
    {"id": "blackheart", "name": "Blackheart", "alias": "Son of Mephisto", "continuity": "Comics", "power": 76, "tier": "elite", "abilities": ["Hellfire", "Soul torment", "Demonic strength"], "blurb": "Hell's heir, collecting fear the way others collect trophies.", "wikiTitle": "Blackheart"},
    {"id": "terrax", "name": "Terrax", "alias": "Tyros", "continuity": "Comics", "power": 73, "tier": "elite", "abilities": ["Earth control", "Cosmic axe", "Flight"], "blurb": "A herald who lifts cities the way others lift shields.", "wikiTitle": "Terrax"},
    {"id": "abomination", "name": "Abomination", "alias": "Emil Blonsky", "continuity": "MCU", "power": 65, "tier": "elite", "abilities": ["Gamma strength", "Durability", "Brutality"], "blurb": "The Hulk's reflection, sharpened into a weapon.", "wikiTitle": "Abomination_(character)"},
    {"id": "captain-britain", "name": "Captain Britain", "alias": "Brian Braddock", "continuity": "Comics", "power": 68, "tier": "elite", "abilities": ["Otherworld strength", "Flight", "Energy sword"], "blurb": "A champion sworn to a isle and the worlds behind it.", "wikiTitle": "Captain_Britain"},
    {"id": "hyperion", "name": "Hyperion", "alias": "Squadron powerhouse", "continuity": "Comics", "power": 80, "tier": "elite", "abilities": ["Solar strength", "Atomic vision", "Flight"], "blurb": "Sun-fed strength aimed like a weapon.", "wikiTitle": "Hyperion_(Marvel_Comics)"},
    {"id": "shuma-gorath", "name": "Shuma-Gorath", "alias": "He Who Sleeps", "continuity": "Comics", "power": 93, "tier": "cosmic", "abilities": ["Elder god magic", "Dimensional breach", "Mind crush"], "blurb": "An old god whose waking is a continent's problem.", "wikiTitle": "Shuma-Gorath"},
    {"id": "cyttorak", "name": "Cyttorak", "alias": "Demon of the Crimson Cosmos", "continuity": "Comics", "power": 86, "tier": "cosmic", "abilities": ["Crimson gem", "Unstoppable force", "Demonic pact"], "blurb": "The power that turns a man into a walking avalanche.", "wikiTitle": "Cyttorak"},
    {"id": "tiamut", "name": "Tiamut", "alias": "The Dreaming Celestial", "continuity": "MCU", "power": 91, "tier": "cosmic", "abilities": ["Celestial emergence", "World reshape", "Cosmic energy"], "blurb": "A sleeping Celestial whose birth can rewrite a planet.", "wikiTitle": "Tiamut"},
    {"id": "nightmare", "name": "Nightmare", "alias": "Lord of dreams", "continuity": "Comics", "power": 85, "tier": "cosmic", "abilities": ["Dream realm", "Fear feeding", "Illusion"], "blurb": "Close your eyes, and his kingdom already has you.", "wikiTitle": "Nightmare_(Marvel_Comics)"},
    {"id": "chthon", "name": "Chthon", "alias": "Elder god", "continuity": "Comics", "power": 94, "tier": "cosmic", "abilities": ["Darkhold", "Chaos magic", "Possession"], "blurb": "The author of the Darkhold, still writing through other hands.", "wikiTitle": "Chthon_(Marvel_Comics)"},
    {"id": "the-stranger", "name": "The Stranger", "alias": "Cosmic wanderer", "continuity": "Comics", "power": 89, "tier": "cosmic", "abilities": ["Cosmic analysis", "Matter reshape", "Energy form"], "blurb": "A traveler who studies worlds by testing how hard they break.", "wikiTitle": "Stranger_(Marvel_Comics)"},
    {"id": "mad-jim-jaspers", "name": "Mad Jim Jaspers", "alias": "Jaspers warp", "continuity": "Comics", "power": 91, "tier": "cosmic", "abilities": ["Reality warp", "Madness field", "Matter rewrite"], "blurb": "A smile that unmakes physics.", "wikiTitle": "Mad_Jim_Jaspers"},
    {"id": "zom", "name": "Zom", "alias": "Demon", "continuity": "Comics", "power": 87, "tier": "cosmic", "abilities": ["Demonic magic", "Soul hunger", "Dimensional terror"], "blurb": "A hunger from the dark that even sorcerers lock away.", "wikiTitle": "Zom_(comics)"},
    {"id": "chaos-king", "name": "Chaos King", "alias": "Amatsu-Mikaboshi", "continuity": "Comics", "power": 95, "tier": "cosmic", "abilities": ["Primordial chaos", "God devouring", "Dark army"], "blurb": "The dark before creation, wearing a god's stolen face.", "wikiTitle": "Amatsu-Mikaboshi"},
    {"id": "the-void", "name": "The Void", "alias": "Sentry's shadow", "continuity": "Comics", "power": 90, "tier": "cosmic", "abilities": ["Dark matter", "Fear", "Reality stain"], "blurb": "Every golden gift casts this shadow, and the shadow wants out.", "wikiTitle": "Void_(comics)"},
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
    roster = json.loads(CHARS.read_text(encoding="utf-8"))
    existing = {hero["id"] for hero in roster}
    for source in NEW:
        hero = dict(source)
        if hero["id"] in existing:
            continue
        title = hero.pop("wikiTitle")
        image = resolve_image(title)
        hero["imageUrl"] = image
        print(("OK" if image else "MISSING"), hero["id"], title)
        roster.append(hero)
        existing.add(hero["id"])
        time.sleep(0.35)
    CHARS.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("count", len(roster), "missing", [h["id"] for h in roster if not h.get("imageUrl")])


if __name__ == "__main__":
    main()
