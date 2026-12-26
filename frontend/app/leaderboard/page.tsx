"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { StatusPanel } from "@/components/StatusPanel";
import { HallPresence } from "@/components/HallPresence";
import { getHallFeats, getLeaderboard } from "@/lib/api";
import { readUser } from "@/lib/auth";
import type { HallFeat, UserProfile } from "@/lib/types";

export default function LeaderboardPage() {
  const [rows, setRows] = useState<UserProfile[] | null>(null);
  const [error, setError] = useState("");
  const [me, setMe] = useState<string | null>(null);
  const [feats, setFeats] = useState<HallFeat[]>([]);

  useEffect(() => {
    setMe(readUser()?.id ?? null);
    getLeaderboard()
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Leaderboard unavailable"));
    getHallFeats()
      .then(setFeats)
      .catch(() => setFeats([]));
  }, []);

  return (
    <main className="page-shell">
      <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Hall standings</p>
      <h1 className="display mt-2 text-5xl text-white md:text-7xl">Leaderboard</h1>
      <p className="mt-3 max-w-2xl text-[#d8cbb6]">Ranked by battle wins, then both wins, then average selected power.</p>
      <div className="mt-6">
        <HallPresence compact />
      </div>
      <p className="mt-4">
        <Link href="/cup" className="text-sm uppercase tracking-[0.16em] text-[#f0c14b]">
          Open this week's cup
        </Link>
      </p>
      <section className="mt-8 grid gap-4 md:grid-cols-2">
        {[
          ["gods", "Hall of Gods", "Most expensive ranked pickup"],
          ["shame", "Hall of Shame", "Best ranked $0 steal"],
        ].map(([key, title, label]) => {
          const feat = feats.find((item) => item.featKey === key);
          return (
            <article key={key} className="panel rounded-3xl p-6">
              <p className="text-xs uppercase tracking-[0.28em] text-[#f0c14b]">{title}</p>
              <h2 className="display mt-2 text-3xl text-white">{feat ? feat.heroName : "Waiting for a ranked match"}</h2>
              <p className="mt-2 text-[#d8cbb6]">
                {feat ? `${feat.champion} · $${feat.paid} · ${feat.power} power` : label}
              </p>
            </article>
          );
        })}
      </section>
      {error ? (
        <section className="panel mt-6 rounded-3xl p-6">
          <p className="text-[#ff7a73]">{error}</p>
        </section>
      ) : null}
      {!rows && !error ? (
        <div className="mt-8 grid place-items-center">
          <StatusPanel message="Reading the standings..." />
        </div>
      ) : null}
      {rows ? (
      <section className="panel mt-8 overflow-x-auto rounded-3xl p-4 md:p-6">
        <table className="rank-table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Champion</th>
              <th>Wins</th>
              <th>Both wins</th>
              <th>Avg power</th>
              <th>Losses</th>
              <th>Draws</th>
              <th>Matches</th>
              <th>Streak</th>
              <th>Win rate</th>
            </tr>
          </thead>
          <tbody>
            {(rows ?? []).map((row) => (
              <tr key={row.id} className={row.id === me ? "is-me" : undefined}>
                <td>{row.rank ?? "—"}</td>
                <td>
                  <Link href={`/profile?id=${encodeURIComponent(row.id)}`} className="rank-champion">
                    {row.picture ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={row.picture} alt="" className="h-8 w-8 rounded-full object-cover" />
                    ) : (
                      <span className="grid h-8 w-8 place-items-center rounded-full bg-[#e10600] text-xs">{row.name.slice(0, 1)}</span>
                    )}
                    <span>
                      {row.name}
                      {row.hallRole ? <small className="rank-role">{row.hallRole}</small> : null}
                      {row.titles?.length ? (
                        <small className="rank-titles">
                          {row.titles
                            .slice(0, 3)
                            .map((title) => `${title.label} ×${title.earnedCount}`)
                            .join(" · ")}
                        </small>
                      ) : null}
                    </span>
                  </Link>
                </td>
                <td>{row.wins}</td>
                <td>{row.bothWins ?? 0}</td>
                <td>{row.averagePower ?? "—"}</td>
                <td>{row.losses}</td>
                <td>{row.draws}</td>
                <td>{row.matches}</td>
                <td>{row.streak ? `${row.streak > 0 ? "W" : "L"}${Math.abs(row.streak)}` : "—"}</td>
                <td>{row.winRate}%</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows && rows.length === 0 ? (
          <div className="px-2 py-6">
            <p className="text-[#b7aa96]">No signed-in champions yet. Sign in, lock a username, and finish a battle to claim the first rank.</p>
            <Link href="/play" className="btn-primary mt-4 rounded-full px-5 py-2 text-sm uppercase tracking-[0.16em]">
              Start a draft
            </Link>
          </div>
        ) : null}
      </section>
      ) : null}
    </main>
  );
}
