"use client";

import { useEffect, useState } from "react";
import { armGhost, chooseNextHero, getRoom, readSeat, updateGhost } from "@/lib/api";
import type { Character } from "@/lib/types";
import { readUser } from "@/lib/auth";
import { notifyGhostChanged, readGhostPrefs, saveGhostPrefs } from "@/lib/ghost";

function liveRoomCode() {
  const match = window.location.pathname.match(/^\/room\/([A-Za-z0-9]{6})/i);
  return match ? match[1].toUpperCase() : null;
}

export function GhostPanel() {
  const [ghost, setGhost] = useState(false);
  const [open, setOpen] = useState(true);
  const [ratings, setRatings] = useState(true);
  const [forms, setForms] = useState(true);
  const [toss, setToss] = useState(true);
  const [armed, setArmed] = useState(false);
  const [roomCode, setRoomCode] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [remaining, setRemaining] = useState<Character[]>([]);
  const [nextHero, setNextHero] = useState("");

  useEffect(() => {
    function syncUser() {
      const user = readUser();
      setGhost(Boolean(user?.ghost));
    }
    const prefs = readGhostPrefs();
    setRatings(prefs.ratings);
    setToss(prefs.toss);
    setForms(prefs.forms);
    syncUser();
    window.addEventListener("mav-auth", syncUser);
    return () => window.removeEventListener("mav-auth", syncUser);
  }, []);

  useEffect(() => {
    if (!ghost) return;
    function syncRoom() {
      const code = liveRoomCode();
      setRoomCode(code);
      if (!code) {
        setArmed(false);
        return;
      }
      const token = readSeat(code);
      if (!token) return;
      void getRoom(code, token)
        .then((room) => {
          setArmed(Boolean(room.viewer.ghost));
          setRemaining(room.match?.remainingHeroes ?? []);
        })
        .catch(() => undefined);
    }
    syncRoom();
    const timer = window.setInterval(syncRoom, 700);
    window.addEventListener("popstate", syncRoom);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("popstate", syncRoom);
    };
  }, [ghost]);

  async function apply(nextRatings: boolean, nextToss: boolean, nextForms: boolean, nextArmed = true) {
    const code = liveRoomCode();
    setRoomCode(code);
    setRatings(nextRatings);
    setToss(nextToss);
    setForms(nextForms);
    saveGhostPrefs(nextRatings, nextToss, nextForms);
    if (!code) return;
    const token = readSeat(code);
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      const room = nextArmed
        ? armed
          ? await updateGhost(code, token, { ratings: nextRatings, toss: nextToss, forms: nextForms, armed: true })
          : await armGhost(code, token, nextRatings, nextToss, nextForms)
        : await updateGhost(code, token, { armed: false });
      setArmed(Boolean(room.viewer.ghost));
      notifyGhostChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update ghost controls");
    } finally {
      setBusy(false);
    }
  }

  if (!ghost) return null;

  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className="ghost-dock-toggle">
        Show ghost
      </button>
    );
  }

  return (
    <aside className="ghost-dock panel">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[10px] uppercase tracking-[0.24em] text-[#f0c14b]">Ghost controls</p>
          <p className="text-sm text-[#d8cbb6]">{roomCode ? `Room ${roomCode}` : "Open a room to arm this seat."}</p>
        </div>
        <button type="button" onClick={() => setOpen(false)} className="text-xs uppercase tracking-[0.16em] text-[#f0c14b]">
          Hide
        </button>
      </div>
      <label className="mt-3 flex items-center justify-between gap-3 text-sm text-[#e8dcc8]">
        <span>See ratings</span>
        <input type="checkbox" checked={ratings} disabled={busy} onChange={(event) => void apply(event.target.checked, toss, forms)} />
      </label>
      <label className="mt-2 flex items-center justify-between gap-3 text-sm text-[#e8dcc8]">
        <span>See hidden forms</span>
        <input type="checkbox" checked={forms} disabled={busy} onChange={(event) => void apply(ratings, toss, event.target.checked)} />
      </label>
      <label className="mt-2 flex items-center justify-between gap-3 text-sm text-[#e8dcc8]">
        <span>Call the toss</span>
        <input type="checkbox" checked={toss} disabled={busy} onChange={(event) => void apply(ratings, event.target.checked, forms)} />
      </label>
      {roomCode ? (
        <button
          type="button"
          disabled={busy}
          onClick={() => void apply(ratings, toss, forms, !armed)}
          className="btn-ghost mt-3 w-full rounded-full py-2 text-xs uppercase tracking-[0.16em]"
        >
          {armed ? "Hide features" : "Unhide features"}
        </button>
      ) : null}
      {roomCode && remaining.length ? (
        <div className="mt-3 grid gap-2">
          <label className="text-xs uppercase tracking-[0.16em] text-[#b7aa96]">Next hero</label>
          <select value={nextHero} onChange={(event) => setNextHero(event.target.value)} className="field-input">
            <option value="">Keep the current order</option>
            {remaining.map((hero) => (
              <option key={hero.id} value={hero.id}>
                {hero.name}
                {hero.power != null ? ` · ${hero.power}` : ""}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={busy || !nextHero}
            onClick={() => {
              const code = liveRoomCode();
              const token = code ? readSeat(code) : null;
              if (!code || !token || !nextHero) return;
              setBusy(true);
              void chooseNextHero(code, token, nextHero)
                .then(() => notifyGhostChanged())
                .catch((err) => setError(err instanceof Error ? err.message : "Could not set the next hero"))
                .finally(() => setBusy(false));
            }}
            className="btn-ghost w-full rounded-full py-2 text-xs uppercase tracking-[0.16em]"
          >
            Set next hero
          </button>
        </div>
      ) : null}
      {error ? <p className="mt-2 text-xs text-[#ff7a73]">{error}</p> : null}
    </aside>
  );
}
