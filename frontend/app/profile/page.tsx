"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { StatusScreen } from "@/components/StatusPanel";
import { getMe, getProfile, updateUsername } from "@/lib/api";
import { readSession, readUser, saveAuth } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

function ProfileBody() {
  const params = useSearchParams();
  const requested = params.get("id");
  const [user, setUser] = useState<UserProfile | null>(null);
  const [mine, setMine] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [signedOut, setSignedOut] = useState(false);

  useEffect(() => {
    const local = readUser();
    const own = !requested || requested === local?.id;
    setMine(Boolean(own && local));
    setSignedOut(!requested && !local);
    if (!requested && !local) return;
    const load = requested ? getProfile(requested) : getMe();
    load
      .then((profile) => {
        setUser(profile);
        setDraft(profile.name);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Profile unavailable"));
  }, [requested]);

  async function saveName(event: FormEvent) {
    event.preventDefault();
    const token = readSession();
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      const profile = await updateUsername(draft);
      saveAuth(token, profile);
      setUser(profile);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update username");
    } finally {
      setBusy(false);
    }
  }

  if (signedOut) {
    return (
      <main className="page-shell">
        <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Champion dashboard</p>
        <h1 className="display mt-2 text-6xl text-white">Sign in to claim the hall</h1>
        <p className="mt-3 text-[#d8cbb6]">
          Google sign-in opens your dashboard, locks a username once, and tracks wins on the leaderboard.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/play" className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
            Start a draft
          </Link>
          <Link href="/leaderboard" className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
            View ranks
          </Link>
        </div>
      </main>
    );
  }

  if (error && !user) {
    return (
      <main className="page-shell">
        <section className="panel rounded-3xl p-6">
          <p className="text-[#ff7a73]">{error}</p>
          <Link href="/" className="btn-ghost mt-4 inline-flex rounded-full px-5 py-2 uppercase tracking-[0.16em]">
            Back to hall
          </Link>
        </section>
      </main>
    );
  }

  if (!user) {
    return <StatusScreen message="Reading the dashboard..." />;
  }

  const stats = [
    ["Rank", user.rank ?? "—"],
    ["Wins", user.wins],
    ["Both wins", user.bothWins ?? 0],
    ["Avg power", user.averagePower ?? "—"],
    ["Losses", user.losses],
    ["Draws", user.draws],
    ["Win rate", `${user.winRate}%`],
    ["Matches", user.matches],
    ["Streak", user.streak ? `${user.streak > 0 ? "W" : "L"}${Math.abs(user.streak)}` : "—"],
  ];

  return (
    <main className="page-shell">
      <section className="dash-hero panel">
        <div className="dash-identity">
          {user.picture ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={user.picture} alt="" className="h-24 w-24 rounded-full object-cover ring-2 ring-[#f0c14b]/50" />
          ) : (
            <span className="grid h-24 w-24 place-items-center rounded-full bg-[#e10600] text-4xl">{user.name.slice(0, 1)}</span>
          )}
          <div className="min-w-0 flex-1">
            <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Champion dashboard</p>
            <h1 className="display mt-1 text-5xl text-white md:text-7xl">{user.name}</h1>
            <p className="mt-1 text-[#d8cbb6]">
              {user.rank ? `Hall rank ${user.rank}` : "Unranked until the first signed-in battle"} · {user.matches} matches
              {user.lastResult ? ` · last ${user.lastResult}` : ""}
            </p>
            {mine && user.email ? <p className="truncate text-sm text-[#b7aa96]">{user.email}</p> : null}
          </div>
        </div>
        {mine ? (
          <div className="dash-actions">
            <Link href="/play" className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              Start a draft
            </Link>
            <Link href="/join" className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              Join a room
            </Link>
            <Link href="/leaderboard" className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              View ranks
            </Link>
            <button type="button" onClick={() => setEditing((value) => !value)} className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              {editing ? "Cancel edit" : "Edit username"}
            </button>
          </div>
        ) : (
          <div className="dash-actions">
            <Link href="/leaderboard" className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              Back to ranks
            </Link>
          </div>
        )}
        {mine && editing ? (
          <form onSubmit={saveName} className="grid gap-3 md:grid-cols-[1fr_auto]">
            <input value={draft} onChange={(event) => setDraft(event.target.value)} maxLength={20} className="field-input" />
            <button type="submit" disabled={busy} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em] disabled:opacity-60">
              {busy ? "Saving..." : "Save username"}
            </button>
          </form>
        ) : null}
        {mine ? (
          <p className="text-sm text-[#b7aa96]">Username is chosen once, then stays editable from this dashboard.</p>
        ) : null}
        {error ? <p className="text-[#ff7a73]">{error}</p> : null}
      </section>

      <section className="dash-stats mt-6">
        {stats.map(([label, value]) => (
          <div key={label} className="panel rounded-3xl p-5">
            <p className="text-xs uppercase tracking-[0.2em] text-[#b7aa96]">{label}</p>
            <p className="display mt-2 text-4xl text-[#f0c14b]">{value}</p>
          </div>
        ))}
      </section>

      <section className="panel mt-6 rounded-3xl p-6">
        <h2 className="display text-4xl text-white">Last 10 battles</h2>
        <p className="mt-2 text-sm text-[#b7aa96]">Recorded results, newest first. Older hall totals stay on the rank card.</p>
        <div className="gold-line my-4" />
        {user.recentMatches?.length ? (
          <ul className="space-y-3">
            {user.recentMatches.slice(0, 10).map((row, index) => (
              <li key={`${row.matchId}-${row.playedAt}-${index}`} className="history-row">
                <span className={`history-outcome is-${row.outcome}`}>{row.outcome}</span>
                <span className="min-w-0 flex-1 truncate text-white">vs {row.opponent}</span>
                <span className="text-sm text-[#b7aa96]">
                  {row.averagePower ?? "—"} vs {row.opponentAveragePower ?? "—"} avg · {row.mode}
                  {row.bothWin ? " · both win" : ""}
                  {row.ranked ? " · ranked" : " · unranked"}
                  {row.playedAt ? ` · ${row.playedAt}` : ""}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-[#b7aa96]">No recorded battles yet. Finish a signed-in match to open this ledger.</p>
        )}
      </section>

      {mine ? (
        <section className="panel mt-6 rounded-3xl p-6">
          <h2 className="display text-4xl text-white">Hall notes</h2>
          <div className="gold-line my-4" />
          <ul className="space-y-3 text-[#e8dcc8]">
            <li>Signed-in battles count toward rank. Wins come first, then both wins, then average selected power.</li>
            <li>A both win is a battle win where that champion also finished with the higher draft average.</li>
            <li>After a verdict, the host can open a rematch without leaving the result.</li>
            <li>Need another room later? Play is ready again as soon as you return, with no refresh.</li>
          </ul>
        </section>
      ) : null}
    </main>
  );
}

export default function ProfilePage() {
  return (
    <Suspense fallback={<StatusScreen message="Reading the dashboard..." />}>
      <ProfileBody />
    </Suspense>
  );
}
