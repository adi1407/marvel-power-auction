import type { Character } from "@/lib/types";

export type SlamMotif = "lightning" | "web" | "mystic" | "fire" | "metal" | "gold";

export function slamMotif(hero: Character | null | undefined): SlamMotif {
  if (!hero) return "gold";
  const blob = `${hero.id} ${hero.name} ${hero.alias} ${hero.abilities.join(" ")}`.toLowerCase();
  if (/thor|lightning|thunder|stormbreaker|mjolnir|storm/.test(blob)) return "lightning";
  if (/spider|web/.test(blob)) return "web";
  if (/strange|scarlet|witch|mystic|magic|sorcer|illusion/.test(blob)) return "mystic";
  if (/torch|phoenix|fire|flame|ghost rider|nova/.test(blob)) return "fire";
  if (/iron|war machine|metal|armor|armour|colossus|ultron|steel/.test(blob)) return "metal";
  return "gold";
}
