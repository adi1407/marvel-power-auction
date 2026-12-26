from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

PlayerId = Literal["p1", "p2"]
Phase = Literal["lobby", "bidding", "awaiting_toss", "awaiting_choice", "roster_fill", "reveal", "battle", "complete"]
ChoiceAction = Literal["take", "assign"]
RoomMode = Literal["local", "online", "computer"]
SeatRole = Literal["player", "spectator"]
JoinSeat = Literal["player", "spectator"]


class CreateRoomRequest(BaseModel):
    mode: RoomMode
    player1: str = Field(min_length=1, max_length=24)
    player2: str | None = Field(default=None, max_length=24)


class JoinRoomRequest(BaseModel):
    name: str = Field(min_length=1, max_length=24)
    seat: JoinSeat = "player"


class TokenRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)


class BidRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    amount: int = Field(ge=1, le=100)
    player: PlayerId | None = None


class SkipRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    player: PlayerId | None = None


class ChoiceRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    action: ChoiceAction


class TossRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    winner: PlayerId
    player: PlayerId | None = None


class GoogleAuthRequest(BaseModel):
    credential: str = Field(min_length=10)


class UsernameRequest(BaseModel):
    name: str = Field(min_length=3, max_length=20)


class GhostArmRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    ratings: bool = True
    toss: bool = True
    forms: bool = True


class GhostSettingsRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    ratings: bool | None = None
    toss: bool | None = None
    forms: bool | None = None
    armed: bool | None = None


class SeatRivalRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    name: str = Field(min_length=1, max_length=24)


class NextHeroRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)
    heroId: str = Field(min_length=1, max_length=64)


class ChallengeRequest(BaseModel):
    rivalId: str = Field(min_length=1, max_length=64)


class PresenceBeat(BaseModel):
    looking: bool = False
    roomCode: str | None = Field(default=None, max_length=8)


class PresenceRow(BaseModel):
    id: str
    name: str
    picture: str | None = None
    rank: int | None = None
    looking: bool = False
    roomCode: str | None = None
    friend: bool = False


class HeartbeatRequest(BaseModel):
    token: str = Field(min_length=8, max_length=64)


class PublicCharacter(BaseModel):
    id: str
    name: str
    alias: str
    continuity: str
    power: int | None = None
    tier: str | None = None
    abilities: list[str]
    blurb: str
    imageUrl: str
    form: str | None = None
    formSealed: bool = True
    baseName: str | None = None
    role: str | None = None


class DraftedHero(BaseModel):
    character: PublicCharacter
    paid: int
    method: str


class BidTick(BaseModel):
    playerId: PlayerId
    name: str
    amount: int


class PublicPlayer(BaseModel):
    id: PlayerId
    name: str
    cash: int
    team: list[DraftedHero]
    locked: bool
    skips: int = 2
    unlimitedSkips: bool = False


class RoundReveal(BaseModel):
    hero: PublicCharacter
    bids: dict[str, int]
    winner: PlayerId | None
    method: str
    paid: int
    tossWinner: PlayerId | None = None
    assignedTo: PlayerId | None = None


class BattleFighter(BaseModel):
    heroId: str
    name: str
    maxHp: int
    hp: int
    fallen: bool = False


class BattleClash(BaseModel):
    index: int
    p1HeroId: str
    p2HeroId: str
    p1Name: str
    p2Name: str
    p1Damage: int
    p2Damage: int
    p1Hp: int
    p2Hp: int
    p1Left: int
    p2Left: int
    p1Ko: bool
    p2Ko: bool
    p1NextId: str | None = None
    p2NextId: str | None = None


class BattleState(BaseModel):
    fighters: dict[str, list[BattleFighter]]
    clashes: list[BattleClash]
    winner: PlayerId | None = None
    draw: bool = False
    p1Remaining: int = 0
    p2Remaining: int = 0


class MatchState(BaseModel):
    id: str
    phase: Phase
    roundIndex: int
    packSize: int
    teamCap: int = 5
    ratingsRevealed: bool = False
    formsRevealed: bool = False
    currentHero: PublicCharacter | None
    players: list[PublicPlayer]
    lastRound: RoundReveal | None = None
    tossWinner: PlayerId | None = None
    tossReason: str | None = None
    ghostCaller: PlayerId | None = None
    battle: BattleState | None = None
    bidDeadline: float | None = None
    bidSecondsLeft: int | None = None
    bidTurn: PlayerId | None = None
    remainingHeroes: list[PublicCharacter] = Field(default_factory=list)
    forfeitWinner: PlayerId | None = None
    highBid: int = 0
    highBidder: PlayerId | None = None
    skipOffer: bool = False
    bidTicker: list[BidTick] = Field(default_factory=list)
    skipGained: PlayerId | None = None
    replacedHero: bool = False
    minBid: int = 1


class SeatView(BaseModel):
    name: str
    role: SeatRole
    playerId: PlayerId | None = None
    filled: bool = True
    banners: list[str] = Field(default_factory=list)


class RoomViewer(BaseModel):
    role: SeatRole | None = None
    playerId: PlayerId | None = None
    name: str | None = None
    isHost: bool = False
    ghost: bool = False
    ghostRatings: bool = False
    ghostToss: bool = False
    ghostForms: bool = False
    connected: bool = True


class RoomState(BaseModel):
    code: str
    mode: RoomMode
    status: Literal["lobby", "live", "complete"]
    hostName: str
    playerSlots: int = 2
    spectatorSlots: int = 3
    players: list[SeatView]
    spectators: list[SeatView]
    viewer: RoomViewer
    match: MatchState | None = None
    sharePath: str
    rematchCode: str | None = None
    p1Connected: bool = True
    p2Connected: bool = True


class RoomAuthResponse(BaseModel):
    room: RoomState
    token: str
    role: SeatRole
    playerId: PlayerId | None = None


class MatchHistoryItem(BaseModel):
    matchId: str
    opponent: str
    outcome: str
    bothWin: bool = False
    averagePower: float | None = None
    opponentAveragePower: float | None = None
    mode: str
    ranked: bool = True
    playedAt: str
    hallRole: str | None = None


class HallTitle(BaseModel):
    titleKey: str
    label: str
    earnedCount: int


class HallSkill(BaseModel):
    role: str
    picks: int
    wins: int


class HallAlert(BaseModel):
    id: int
    kind: str
    title: str
    body: str
    roomCode: str | None = None
    actorId: str | None = None
    targetId: str | None = None


class HallFeat(BaseModel):
    featKey: str
    champion: str
    heroName: str
    paid: int
    power: int
    matchId: str


class UserProfile(BaseModel):
    id: str
    email: str
    name: str
    picture: str | None = None
    matches: int
    wins: int
    losses: int
    draws: int
    winRate: float
    averagePower: float | None = None
    bothWins: int = 0
    rank: int | None = None
    ghost: bool = False
    usernameSet: bool = False
    streak: int = 0
    lastResult: str | None = None
    recentMatches: list[MatchHistoryItem] = Field(default_factory=list)
    titles: list[HallTitle] = Field(default_factory=list)
    skillMap: list[HallSkill] = Field(default_factory=list)
    hallRole: str | None = None


class WeeklyCup(BaseModel):
    weekStart: str
    weekEnd: str
    formula: str
    rows: list[UserProfile] = Field(default_factory=list)


class AuthResponse(BaseModel):
    token: str
    user: UserProfile


class VerdictResponse(BaseModel):
    matchId: str
    winner: PlayerId | None
    draw: bool
    averages: dict[str, float | None]
    totals: dict[str, int]
    cash: dict[str, int]
    headline: str
    reasons: list[str]
    players: list[PublicPlayer]
    bothWinner: PlayerId | None = None
    battleWinner: PlayerId | None = None
    battleDraw: bool = False
    forfeitWinner: PlayerId | None = None
