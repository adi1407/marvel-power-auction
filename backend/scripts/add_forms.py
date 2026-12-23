from __future__ import annotations

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "characters.json"


def tier_for(power: int) -> str:
    if power >= 85:
        return "cosmic"
    if power >= 65:
        return "elite"
    if power >= 35:
        return "hero"
    return "street"


def form(hero_id: str, slug: str, name: str, power: int, abilities: list[str], blurb: str) -> dict:
    power = max(1, min(100, power))
    return {
        "id": f"{hero_id}-{slug}",
        "name": name,
        "power": power,
        "tier": tier_for(power),
        "abilities": abilities,
        "blurb": blurb,
    }


FAMOUS: dict[str, list[tuple[str, str, int, list[str], str]]] = {
    "thor": [
        ("unworthy", "Thor without Mjolnir", 62, ["Asgardian strength", "Hand-to-hand", "Stormbreaker memory"], "A god still, but the hammer is gone and the sky is quieter."),
        ("mjolnir", "Thor with Mjolnir", 78, ["Mjolnir", "Lightning", "Flight"], "Worthy thunder in one hand, a storm answering every swing."),
        ("odinforce", "Odinforce Thor", 92, ["Odinforce", "Lightning", "All-Father might"], "The throne's power runs through him and the realms feel it."),
        ("runeking", "Rune King Thor", 96, ["Rune magic", "Cosmic sight", "Odinforce"], "One eye traded for the runes, and the storm became prophecy."),
    ],
    "vision": [
        ("no-stone", "Vision without the Mind Stone", 52, ["Density shift", "Flight", "Android strength"], "A brilliant synthezoid whose forehead gem is dark."),
        ("mind-stone", "Vision with the Mind Stone", 74, ["Mind Stone", "Phasing", "Solar beam"], "The stone wakes, and a yellow star burns through steel."),
    ],
    "scarlet-witch-mcu": [
        ("street", "Wanda Maximoff", 58, ["Telekinesis", "Mind hex", "Energy"], "Raw gifts, not yet the witch who can rewrite a town."),
        ("chaos", "Scarlet Witch", 84, ["Chaos magic", "Reality hex", "Energy blasts"], "Grief and chaos magic that can unmake a street or a sky."),
        ("darkhold", "Darkhold Scarlet Witch", 94, ["Darkhold", "Dreamwalking", "Reality rewrite"], "The book is open, and the multiverse is a page she can tear."),
    ],
    "scarlet-witch-comics": [
        ("hex", "Wanda the hex caster", 70, ["Hex bolts", "Probability", "Chaos sparks"], "A hex can turn a sure hit into a miracle or a misfire."),
        ("house", "House of M Scarlet Witch", 93, ["Reality rewrite", "Chaos magic", "Mutant nexus"], "Three words, and the world agrees to be something else."),
    ],
    "hulk": [
        ("banner", "Bruce Banner", 16, ["Genius intellect", "Gamma science", "Tactics"], "The mind is sharp. The other guy is waiting."),
        ("savage", "Savage Hulk", 80, ["Gamma strength", "Rage", "Leap"], "The madder he gets, the harder the ground cracks."),
        ("worldbreaker", "Worldbreaker Hulk", 91, ["Worldbreaker strength", "Gamma", "Rage"], "Each step is a threat to the crust of the planet."),
    ],
    "iron-man": [
        ("no-suit", "Tony Stark unarmored", 28, ["Genius", "Tactics", "Resources"], "A genius with no suit is still dangerous, just not a tank."),
        ("classic", "Iron Man classic armor", 58, ["Repulsors", "Flight", "Armor"], "The suit is a lab, a tank, and a satellite network in one."),
        ("hulkbuster", "Hulkbuster Iron Man", 76, ["Hulkbuster", "Heavy weapons", "Flight"], "A walking fortress built to trade punches with monsters."),
    ],
    "spider-man": [
        ("no-suit", "Peter Parker", 34, ["Spider sense", "Agility", "Intellect"], "The powers are there. The mask is not."),
        ("classic", "Spider-Man", 54, ["Wall crawl", "Spider sense", "Webs"], "Friendly neighborhood strength with a warning in the skull."),
        ("iron-spider", "Iron Spider", 68, ["Iron Spider arms", "Spider sense", "Armor"], "Stark metal and spider sense, a brighter and harder crawl."),
    ],
    "captain-america": [
        ("no-shield", "Steve Rogers unshielded", 40, ["Peak human", "Tactics", "Hand-to-hand"], "The serum remains. The shield is somewhere else."),
        ("shield", "Captain America", 52, ["Vibranium shield", "Peak human", "Leadership"], "A shield that does not yield, and a soldier who will not either."),
        ("worthy", "Worthy Captain America", 80, ["Mjolnir", "Shield", "Peak human"], "The hammer answered, and the soldier became thunder."),
    ],
    "doctor-strange": [
        ("novice", "Stephen Strange novice", 48, ["Basic spells", " intellect", "Sling ring"], "The hands still shake, but the circles have started to close."),
        ("sorcerer", "Doctor Strange", 82, ["Sorcery", "Time stone arts", "Portals"], "A surgeon of reality, cutting a fight into the shape he wants."),
        ("dark", "Strange with the Darkhold", 93, ["Darkhold", "Dreamwalk", "Forbidden spells"], "The forbidden book answers, and the price is already due."),
    ],
    "loki": [
        ("bound", "Loki bound", 46, ["Illusion", "Cunning", "Knives"], "A trickster with fewer doors, still smiling."),
        ("god", "Loki Laufeyson", 72, ["Illusion", "Magic", "Shapeshift"], "Lies with a crown, and a knife behind every smile."),
        ("king", "King Loki", 86, ["Story magic", "Throne power", "Illusion"], "The story bent, and the trickster sat where the throne allowed it."),
    ],
    "jean-grey": [
        ("marvel-girl", "Marvel Girl", 60, ["Telekinesis", "Telepathy", "Flight"], "A bright mind learning how loud the world can be."),
        ("phoenix-spark", "Jean Grey rising", 82, ["Telepathy", "Telekinesis", "Phoenix spark"], "The fire is not fully awake, but the air already burns."),
    ],
    "phoenix": [
        ("host", "Phoenix host", 88, ["Phoenix Force", "Telepathy", "Cosmic fire"], "A human voice wearing a star that eats and remakes."),
        ("white", "White Phoenix", 98, ["White Phoenix", "Creation", "Cosmic fire"], "The fire gone quiet and total, life and death in one breath."),
    ],
    "sentry": [
        ("held", "Sentry restrained", 78, ["Flight", "Strength", "Light"], "A golden hero holding the darker half of himself still."),
        ("unbound", "Sentry unbound", 94, ["Million suns", "Flight", "Reality strain"], "The light is free, and so is the shadow behind it."),
    ],
    "captain-marvel": [
        ("carol", "Carol Danvers", 64, ["Photon bursts", "Flight", "Strength"], "A starfighter still climbing into full burn."),
        ("binary", "Binary Captain Marvel", 90, ["Binary fire", "Flight", "Cosmic strength"], "A living star, punching through warships."),
    ],
    "doctor-doom": [
        ("armor", "Doctor Doom armored", 80, ["Armor", "Sorcery", " intellect"], "A king in iron, science and spell in the same gauntlet."),
        ("god", "God Emperor Doom", 97, ["God Emperor power", "Sorcery", "Will"], "A stolen cosmos answering one man's command."),
    ],
    "thanos-gauntlet": [
        ("no-stones", "Thanos without stones", 84, ["Titan strength", "Tactics", "Blade"], "Still a titan. The glove is only a threat."),
        ("gauntlet", "Thanos with the Infinity Gauntlet", 99, ["Infinity Stones", "Titan strength", "Will"], "Six lights on one hand, and the universe waiting."),
    ],
    "silver-surfer": [
        ("weary", "Norrin Radd", 70, ["Cosmic board", "Flight", "Energy"], "A herald tired of the hunger he announced."),
        ("herald", "Silver Surfer herald", 88, ["Power Cosmic", "Flight", "Board"], "The Power Cosmic, riding a board through suns."),
    ],
    "wolverine": [
        ("no-claws", "Logan", 50, ["Healing", "Senses", "Hand-to-hand"], "The claws are in. The healing is not."),
        ("adamantium", "Wolverine", 62, ["Adamantium claws", "Healing", "Senses"], "Bone, metal, and a temper that does not stay down."),
        ("horseman", "Horseman Wolverine", 78, ["Death claws", "Healing", "Rage"], "A weapon remade, still healing, less willing to stop."),
    ],
    "storm": [
        ("muted", "Ororo Munroe", 58, ["Weather sense", "Leadership", "Hand-to-hand"], "The sky listens, but the gale has not been called."),
        ("goddess", "Storm weather goddess", 80, ["Weather control", "Lightning", "Flight"], "A goddess of weather, calling lightning like a name."),
    ],
    "magneto": [
        ("weary", "Erik Lehnsherr", 66, ["Magnetism", " intellect", "Will"], "The field is there, quieter, still lethal."),
        ("master", "Magneto master of magnetism", 84, ["Magnetism", "Flight", "Metal control"], "Metal answers him, including the iron in a war machine."),
    ],
    "ghost-rider": [
        ("blaze", "Johnny Blaze", 54, ["Hellfire hint", "Riding", "Chain"], "A stunt rider with a bargain already made."),
        ("rider", "Ghost Rider", 78, ["Hellfire", "Penance stare", "Chain"], "A flaming skull, a chain, and a stare that weighs a soul."),
    ],
    "venom": [
        ("eddie", "Eddie Brock", 30, ["Rage", "Street fight", "Obsession"], "The other is silent. The anger is not."),
        ("symbiote", "Venom", 64, ["Symbiote", "Shape bite", "Strength"], "Two hungers in one body, smiling with too many teeth."),
    ],
    "black-panther": [
        ("prince", "T'Challa unarmored", 48, ["Peak human", "Tactics", "Tracking"], "A king without the suit is still a hunter."),
        ("habit", "Black Panther", 60, ["Vibranium suit", "Peak human", "Claws"], "The habit takes the hit and gives it back."),
        ("king", "King Black Panther", 74, ["Vibranium", "Bast", "Leadership"], "Throne, claw, and a nation answering the mask."),
    ],
    "moon-knight": [
        ("marc", "Marc Spector", 42, ["Combat", "Tactics", "Pain tolerance"], "A mercenary with too many names."),
        ("avatar", "Moon Knight", 58, ["Khonshu strength", "Crescent darts", "Night combat"], "The moon's fist, brightest when the city is dark."),
    ],
    "ant-man": [
        ("tiny", "Ant-Man tiny", 50, ["Size change", "Ant control", "Agility"], "Small enough to steal a fight from the inside."),
        ("giant", "Giant-Man", 66, ["Giant size", "Strength", "Reach"], "A building-sized punch from a scientist's belt."),
    ],
    "professor-x": [
        ("walking", "Charles Xavier", 70, ["Telepathy", " intellect", "Leadership"], "A mind that can quiet a room or a battlefield."),
        ("onslaught-hint", "Xavier unbound", 88, ["Vast telepathy", "Astral power", "Will"], "The gentle mask slips, and the psychic weight is enormous."),
    ],
    "odin": [
        ("weary", "Odin the wanderer", 78, ["Asgardian might", "Wisdom", "Spear"], "An old king walking without the full throne behind him."),
        ("allfather", "Odin All-Father", 93, ["Odinforce", "All-Father", "Spear"], "The realms lean when the All-Father stands up."),
    ],
    "spider-adjacent": [],
}


def auto_forms(hero: dict) -> list[dict]:
    hero_id = hero["id"]
    name = hero["name"]
    power = int(hero["power"])
    abilities = list(hero["abilities"])
    blurb = hero["blurb"]
    weaker = max(1, power - 12)
    stronger = min(100, power + 10)
    return [
        form(hero_id, "restrained", f"{name} restrained", weaker, abilities[:2] or abilities, f"{name} is holding back, and the fight shows it."),
        form(hero_id, "base", name, power, abilities, blurb),
        form(hero_id, "unleashed", f"{name} unleashed", stronger, abilities, f"{name} is fully open, and the rating climbs with it."),
    ]


def forms_for(hero: dict) -> list[dict]:
    spec = FAMOUS.get(hero["id"])
    if not spec:
        return auto_forms(hero)
    return [form(hero["id"], slug, name, power, abilities, blurb) for slug, name, power, abilities, blurb in spec]


def main() -> None:
    roster = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    for hero in roster:
        hero["forms"] = forms_for(hero)
    DATA_PATH.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("updated", len(roster), "heroes")


if __name__ == "__main__":
    main()
