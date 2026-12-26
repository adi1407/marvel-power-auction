export type PlayerId = "p1" | "p2";
export type Phase = "lobby" | "bidding" | "awaiting_toss" | "awaiting_choice" | "roster_fill" | "reveal" | "battle" | "complete";
export type RoomMode = "local" | "online" | "computer";
export type SeatRole = "player" | "spectator";

export type Character = {
  id: string;
  name: string;
  alias: string;
  continuity: "MCU" | "Comics" | string;
  power: number | null;
  tier: string | null;
  abilities: string[];
  blurb: string;
  imageUrl: string;
  form?: string | null;
  formSealed?: boolean;
  baseName?: string | null;
  role?: string | null;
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
  skips?: number;
  unlimitedSkips?: boolean;
};

export type BidTick = {
  playerId: PlayerId;
  name: string;
  amount: number;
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

export type BattleFighter = {
  heroId: string;
  name: string;
  maxHp: number;
  hp: number;
  fallen: boolean;
};

export type BattleClash = {
  index: number;
  p1HeroId: string;
  p2HeroId: string;
  p1Name: string;
  p2Name: string;
  p1Damage: number;
  p2Damage: number;
  p1Hp: number;
  p2Hp: number;
  p1Left: number;
  p2Left: number;
  p1Ko: boolean;
  p2Ko: boolean;
  p1NextId?: string | null;
  p2NextId?: string | null;
};

export type BattleState = {
  fighters: Record<string, BattleFighter[]>;
  clashes: BattleClash[];
  winner: PlayerId | null;
  draw: boolean;
  p1Remaining: number;
  p2Remaining: number;
};

export type MatchState = {
  id: string;
  phase: Phase;
  roundIndex: number;
  packSize: number;
  teamCap: number;
  ratingsRevealed: boolean;
  formsRevealed?: boolean;
  currentHero: Character | null;
  players: PublicPlayer[];
  lastRound: RoundReveal | null;
  tossWinner: PlayerId | null;
  tossReason: string | null;
  ghostCaller?: PlayerId | null;
  battle?: BattleState | null;
  bidDeadline?: number | null;
  bidSecondsLeft?: number | null;
  bidTurn?: PlayerId | null;
  remainingHeroes?: Character[];
  forfeitWinner?: PlayerId | null;
  highBid?: number;
  highBidder?: PlayerId | null;
  skipOffer?: boolean;
  bidTicker?: BidTick[];
  skipGained?: PlayerId | null;
  replacedHero?: boolean;
  minBid?: number;
};

export type SeatView = {
  name: string;
  role: SeatRole;
  playerId?: PlayerId | null;
  filled: boolean;
  banners?: string[];
};

export type RoomViewer = {
  role: SeatRole | null;
  playerId: PlayerId | null;
  name: string | null;
  isHost: boolean;
  ghost?: boolean;
  ghostRatings?: boolean;
  ghostToss?: boolean;
  ghostForms?: boolean;
  connected?: boolean;
};

export type RoomState = {
  code: string;
  mode: RoomMode;
  status: "lobby" | "live" | "complete";
  hostName: string;
  playerSlots: number;
  spectatorSlots: number;
  players: SeatView[];
  spectators: SeatView[];
  viewer: RoomViewer;
  match: MatchState | null;
  sharePath: string;
  rematchCode?: string | null;
  p1Connected?: boolean;
  p2Connected?: boolean;
};

export type RoomAuth = {
  room: RoomState;
  token: string;
  role: SeatRole;
  playerId: PlayerId | null;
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
  bothWinner?: PlayerId | null;
  battleWinner?: PlayerId | null;
  battleDraw?: boolean;
  forfeitWinner?: PlayerId | null;
};

export type MatchHistoryItem = {
  matchId: string;
  opponent: string;
  outcome: string;
  bothWin: boolean;
  averagePower: number | null;
  opponentAveragePower?: number | null;
  mode: string;
  ranked: boolean;
  playedAt: string;
  hallRole?: string | null;
};

export type HallTitle = {
  titleKey: string;
  label: string;
  earnedCount: number;
};

export type HallSkill = {
  role: string;
  picks: number;
  wins: number;
};

export type HallAlert = {
  id: number;
  kind: string;
  title: string;
  body: string;
  roomCode?: string | null;
  actorId?: string | null;
  targetId?: string | null;
};

export type PresenceRow = {
  id: string;
  name: string;
  picture: string | null;
  rank: number | null;
  looking: boolean;
  roomCode?: string | null;
  friend: boolean;
};

export type WeeklyCup = {
  weekStart: string;
  weekEnd: string;
  formula: string;
  rows: UserProfile[];
};

export type HallFeat = {
  featKey: string;
  champion: string;
  heroName: string;
  paid: number;
  power: number;
  matchId: string;
};

export type UserProfile = {
  id: string;
  email: string;
  name: string;
  picture: string | null;
  matches: number;
  wins: number;
  losses: number;
  draws: number;
  winRate: number;
  averagePower: number | null;
  bothWins?: number;
  rank: number | null;
  ghost: boolean;
  usernameSet?: boolean;
  streak?: number;
  lastResult?: string | null;
  recentMatches?: MatchHistoryItem[];
  titles?: HallTitle[];
  skillMap?: HallSkill[];
  hallRole?: string | null;
};

export type AuthResponse = {
  token: string;
  user: UserProfile;
};
