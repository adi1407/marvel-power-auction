import type { UserProfile } from "./types";

const SESSION_KEY = "mav-session";
const USER_KEY = "mav-user";

export function readSession() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(SESSION_KEY);
}

export function readUser(): UserProfile | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserProfile;
  } catch {
    return null;
  }
}

export function saveAuth(token: string, user: UserProfile, notify = true) {
  localStorage.setItem(SESSION_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  if (notify) window.dispatchEvent(new Event("mav-auth"));
}

export function clearAuth() {
  localStorage.removeItem(SESSION_KEY);
  localStorage.removeItem(USER_KEY);
  window.dispatchEvent(new Event("mav-auth"));
}

export function authHeaders(): Record<string, string> {
  const token = readSession();
  return token ? { Authorization: `Bearer ${token}` } : {};
}
