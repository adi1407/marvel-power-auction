"use client";

import { FormEvent, useEffect, useState } from "react";
import { updateUsername } from "@/lib/api";
import { readSession, readUser, saveAuth } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

export function UsernameGate() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    function sync() {
      const next = readUser();
      setUser(next);
      if (next && next.usernameSet === false) {
        setName(next.name.slice(0, 20));
      }
    }
    sync();
    window.addEventListener("mav-auth", sync);
    return () => window.removeEventListener("mav-auth", sync);
  }, []);

  if (!user || user.usernameSet !== false) return null;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const token = readSession();
    if (!token || !user) return;
    setBusy(true);
    setError("");
    try {
      const profile = await updateUsername(name);
      saveAuth(token, profile);
      setUser(profile);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save that username");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="username-gate">
      <form onSubmit={onSubmit} className="panel username-card">
        <p className="text-xs uppercase tracking-[0.28em] text-[#f0c14b]">Champion name</p>
        <h2 className="display mt-2 text-4xl text-white">Choose once</h2>
        <p className="mt-2 text-[#d8cbb6]">
          This username stays on your profile and leaderboard. You can edit it later from the dashboard.
        </p>
        <label className="mt-5 block">
          <span className="text-xs uppercase tracking-[0.22em] text-[#b7aa96]">Username</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            maxLength={20}
            autoFocus
            className="field-input mt-2"
          />
        </label>
        {error ? <p className="mt-3 text-sm text-[#ff7a73]">{error}</p> : null}
        <button type="submit" disabled={busy} className="btn-primary mt-5 w-full rounded-full py-3 uppercase tracking-[0.16em] disabled:opacity-60">
          {busy ? "Saving..." : "Lock username"}
        </button>
      </form>
    </div>
  );
}
