export type PlayerId = "p1" | "p2";
export type Phase = "bidding" | "awaiting_choice" | "auto_fill" | "complete";

export type Character = {
  id: string;
  name: string;
  alias: string;
  continuity: "MCU" | "Comics" | string;
  power: number;
  tier: string;
  abilities: string[];
  blurb: string;
  imageUrl: string;
};

export type DraftedHero = {
  character: Character;
  paid: number;
  method: string;
};

export type PublicPlayer = {
  id: PlayerId;
  name: string;
  cash: number;
  team: DraftedHero[];
  locked: boolean;
};

export type RoundReveal = {
  hero: Character;
  bids: Record<string, number>;
  winner: PlayerId | null;
  method: string;
  paid: number;
  tossWinner?: PlayerId | null;
  assignedTo?: PlayerId | null;
};

export type MatchState = {
  id: string;
  phase: Phase;
  roundIndex: number;
  packSize: number;
  teamCap: number;
  currentHero: Character | null;
  players: PublicPlayer[];
  lastRound: RoundReveal | null;
  tossWinner: PlayerId | null;
  tossReason: string | null;
};

export type Verdict = {
  matchId: string;
  winner: PlayerId | null;
  draw: boolean;
  averages: Record<string, number | null>;
  totals: Record<string, number>;
  cash: Record<string, number>;
  headline: string;
  reasons: string[];
  players: PublicPlayer[];
};
