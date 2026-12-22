import type { MatchState, PlayerId, Verdict } from "./types";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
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

export function createMatch(player1: string, player2: string) {
  return request<MatchState>("/matches", {
    method: "POST",
    body: JSON.stringify({ player1, player2 }),
  });
}

export function getMatch(id: string) {
  return request<MatchState>(`/matches/${id}`);
}

export function placeBid(id: string, player: PlayerId, amount: number) {
  return request<MatchState>(`/matches/${id}/bid`, {
    method: "POST",
    body: JSON.stringify({ player, amount }),
  });
}

export function resolveChoice(id: string, player: PlayerId, action: "take" | "assign") {
  return request<MatchState>(`/matches/${id}/choice`, {
    method: "POST",
    body: JSON.stringify({ player, action }),
  });
}

export function autofill(id: string) {
  return request<MatchState>(`/matches/${id}/autofill`, {
    method: "POST",
  });
}

export function getVerdict(id: string) {
  return request<Verdict>(`/matches/${id}/verdict`);
}
