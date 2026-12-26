"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { StatusScreen } from "@/components/StatusPanel";
import { addFriend, challengeRival, getFriends, getMe, getProfile, removeFriend, saveSeat, updateUsername } from "@/lib/api";
import { readSession, readUser, saveAuth } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

function ProfileBody() {
  const router = useRouter();
  const params = useSearchParams();
  const requested = params.get("id");
  const [user, setUser] = useState<UserProfile | null>(null);
  const [mine, setMine] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [signedOut, setSignedOut] = useState(false);
  const [friends, setFriends] = useState<UserProfile[]>([]);
  const [isFriend, setIsFriend] = useState(false);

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
    if (readSession()) {
      getFriends()
        .then((rows) => {
          setFriends(rows);
          setIsFriend(Boolean(requested && rows.some((row) => row.id === requested)));
        })
        .catch(() => setFriends([]));
    }
  }, [requested]);

  async function onChallenge() {
    if (!user) return;
    if (!readSession()) {
      setError("Sign in to challenge this champion.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const created = await challengeRival(user.id);
      saveSeat(created.room.code, created.token);
      router.push(`/room/${created.room.code}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open that challenge");
      setBusy(false);
    }
  }

  async function onFriend() {
    if (!user) return;
    if (!readSession()) {
      setError("Sign in to add a friend.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const rows = isFriend ? await removeFriend(user.id) : await addFriend(user.id);
      setFriends(rows);
      setIsFriend(!isFriend);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update friends");
    } finally {
      setBusy(false);
    }
  }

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
            <button type="button" disabled={busy} onClick={() => void onChallenge()} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em] disabled:opacity-60">
              Challenge
            </button>
            <button type="button" disabled={busy} onClick={() => void onFriend()} className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em] disabled:opacity-60">
              {isFriend ? "Remove friend" : "Add friend"}
            </button>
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
        <h2 className="display text-4xl text-white">Earned titles</h2>
        <p className="mt-2 text-sm text-[#b7aa96]">
          Titles land after ranked wins. The count is how many times each one was earned.
          {user.hallRole ? ` Current hall role: ${user.hallRole}.` : ""}
        </p>
        <div className="gold-line my-4" />
        {user.titles?.length ? (
          <ul className="title-grid">
            {user.titles.map((title) => (
              <li key={title.titleKey} className="title-chip">
                <strong>{title.label}</strong>
                <span>×{title.earnedCount}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-[#b7aa96]">No titles yet. A ranked win awards the first Hall Victor.</p>
        )}
      </section>

      <section className="panel mt-6 rounded-3xl p-6">
        <h2 className="display text-4xl text-white">Skill map</h2>
        <p className="mt-2 text-sm text-[#b7aa96]">
          Free Fire-style roles for this hall: Attacker, Medic, Guardian, Scout, Tactician, Marksman, and Cosmic.
          Older matches stay on the rank card; role picks fill in from battles after this map opened.
        </p>
        <div className="gold-line my-4" />
        <ul className="skill-map">
          {(user.skillMap?.length ? user.skillMap : []).map((row) => (
            <li key={row.role} className="skill-row">
              <span>{row.role}</span>
              <span>
                {row.picks} picks · {row.wins} wins
              </span>
            </li>
          ))}
        </ul>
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
                  {row.hallRole ? ` · ${row.hallRole}` : ""}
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
          <h2 className="display text-4xl text-white">Friends</h2>
          <div className="gold-line my-4" />
          {friends.length ? (
            <ul className="space-y-3">
              {friends.map((friend) => (
                <li key={friend.id} className="flex flex-wrap items-center justify-between gap-3">
                  <Link href={`/profile?id=${encodeURIComponent(friend.id)}`} className="text-white">
                    {friend.name}
                    {friend.rank ? ` · rank ${friend.rank}` : ""}
                  </Link>
                  <Link href={`/profile?id=${encodeURIComponent(friend.id)}`} className="text-xs uppercase tracking-[0.16em] text-[#f0c14b]">
                    Open profile
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-[#b7aa96]">No friends yet. Open a rival profile and add them.</p>
          )}
        </section>
      ) : null}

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
