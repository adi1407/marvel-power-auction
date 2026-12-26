import { authHeaders } from "./auth";
import type {
  AuthResponse,
  PlayerId,
  RoomAuth,
  RoomMode,
  RoomState,
  SeatRole,
  HallAlert,
  HallFeat,
  PresenceRow,
  UserProfile,
  Verdict,
  WeeklyCup,
} from "./types";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  if (!response.ok) {
    let detail = "Request failed";
    try {
      const body = await response.json();
      detail = body.detail ?? detail;
    } catch {
      detail = response.statusText;
    }
    throw new Error(typeof detail === "string" ? detail : "Request failed");
  }
  return response.json() as Promise<T>;
}

export function seatKey(code: string) {
  return `mav-seat-${code.toUpperCase()}`;
}

export function saveSeat(code: string, token: string) {
  const key = seatKey(code);
  sessionStorage.setItem(key, token);
  localStorage.setItem(key, token);
}

export function readSeat(code: string) {
  const key = seatKey(code);
  return sessionStorage.getItem(key) ?? localStorage.getItem(key);
}

export function loginGoogle(credential: string) {
  return request<AuthResponse>("/auth/google", {
    method: "POST",
    body: JSON.stringify({ credential }),
  });
}

export function logoutGoogle() {
  return request<{ ok: boolean }>("/auth/logout", { method: "POST" });
}

export function getMe() {
  return request<UserProfile>("/me");
}

export function getLeaderboard() {
  return request<UserProfile[]>("/leaderboard");
}

export function getHallFeats() {
  return request<HallFeat[]>("/hall-feats");
}

export function getHallAlerts(since = 0) {
  return request<HallAlert[]>(`/alerts?since=${since}`);
}

export function getWeeklyCup() {
  return request<WeeklyCup>("/weekly-cup");
}

export function getPresence() {
  return request<PresenceRow[]>("/presence");
}

export function beatPresence(looking: boolean, roomCode?: string | null) {
  return request<PresenceRow[]>("/presence", {
    method: "POST",
    body: JSON.stringify({ looking, roomCode: roomCode ?? null }),
  });
}

export function getFriends() {
  return request<UserProfile[]>("/friends");
}

export function addFriend(friendId: string) {
  return request<UserProfile[]>(`/friends/${encodeURIComponent(friendId)}`, { method: "POST" });
}

export function removeFriend(friendId: string) {
  return request<UserProfile[]>(`/friends/${encodeURIComponent(friendId)}`, { method: "DELETE" });
}

export function challengeRival(rivalId: string) {
  return request<RoomAuth>("/challenges", {
    method: "POST",
    body: JSON.stringify({ rivalId }),
  });
}

export function getProfile(id: string) {
  return request<UserProfile>(`/profiles/${encodeURIComponent(id)}`);
}

export function updateUsername(name: string) {
  return request<UserProfile>("/me/username", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function leaveRoom(code: string, token: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/leave`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function seatRival(code: string, token: string, name: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/seat-rival`, {
    method: "POST",
    body: JSON.stringify({ token, name }),
  });
}

export function chooseNextHero(code: string, token: string, heroId: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/next-hero`, {
    method: "POST",
    body: JSON.stringify({ token, heroId }),
  });
}

export function createRoom(mode: RoomMode, player1: string, player2?: string) {
  return request<RoomAuth>("/rooms", {
    method: "POST",
    body: JSON.stringify({ mode, player1, player2 }),
  });
}

export function joinRoom(code: string, name: string, seat: SeatRole) {
  return request<RoomAuth>(`/rooms/${code.toUpperCase()}/join`, {
    method: "POST",
    body: JSON.stringify({ name, seat }),
  });
}

export function getRoom(code: string, token?: string | null) {
  const query = token ? `?token=${encodeURIComponent(token)}` : "";
  return request<RoomState>(`/rooms/${code.toUpperCase()}${query}`);
}

export function rematchRoom(code: string, token: string) {
  return request<RoomAuth>(`/rooms/${code.toUpperCase()}/rematch`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function startRoom(code: string, token: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/start`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function placeBid(code: string, token: string, amount: number, player?: PlayerId) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/bid`, {
    method: "POST",
    body: JSON.stringify({ token, amount, player }),
  });
}

export function skipHero(code: string, token: string, player?: PlayerId) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/skip`, {
    method: "POST",
    body: JSON.stringify({ token, player }),
  });
}

export function takeFree(code: string, token: string, player?: PlayerId) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/take`, {
    method: "POST",
    body: JSON.stringify({ token, player }),
  });
}

export function decideToss(code: string, token: string, winner: PlayerId, player?: PlayerId) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/toss`, {
    method: "POST",
    body: JSON.stringify({ token, winner, player }),
  });
}

export function resolveChoice(code: string, token: string, action: "take" | "assign") {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/choice`, {
    method: "POST",
    body: JSON.stringify({ token, action }),
  });
}

export function fillRemaining(code: string, token: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/fill`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function continueRound(code: string, token: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/continue`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function finishBattle(code: string, token: string) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/finish-battle`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function battleSeenKey(code: string) {
  return `mav-battle-seen-${code.toUpperCase()}`;
}

export function recapSeenKey(code: string) {
  return `mav-recap-seen-${code.toUpperCase()}`;
}

export function walkoutSeenKey(code: string) {
  return `mav-walkout-seen-${code.toUpperCase()}`;
}

export function getVerdict(code: string) {
  return request<Verdict>(`/rooms/${code.toUpperCase()}/verdict`);
}

export function armGhost(code: string, token: string, ratings: boolean, toss: boolean, forms: boolean) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/ghost`, {
    method: "POST",
    body: JSON.stringify({ token, ratings, toss, forms }),
  });
}

export function updateGhost(
  code: string,
  token: string,
  settings: { ratings?: boolean; toss?: boolean; forms?: boolean; armed?: boolean },
) {
  return request<RoomState>(`/rooms/${code.toUpperCase()}/ghost-settings`, {
    method: "POST",
    body: JSON.stringify({ token, ...settings }),
  });
}
