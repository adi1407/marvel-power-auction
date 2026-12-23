"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getLeaderboard } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

export default function LeaderboardPage() {
  const [rows, setRows] = useState<UserProfile[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getLeaderboard()
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Leaderboard unavailable"));
  }, []);

  return (
    <main className="page-shell">
      <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Hall standings</p>
      <h1 className="display mt-2 text-5xl text-white md:text-7xl">Leaderboard</h1>
      <p className="mt-3 max-w-2xl text-[#d8cbb6]">Ranked by wins, then win rate, then matches played.</p>
      {error ? <p className="mt-6 text-[#ff7a73]">{error}</p> : null}
      <section className="panel mt-8 overflow-x-auto rounded-3xl p-4 md:p-6">
        <table className="rank-table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Champion</th>
              <th>Wins</th>
              <th>Losses</th>
              <th>Draws</th>
              <th>Win rate</th>
              <th>Avg power</th>
            </tr>
          </thead>
          <tbody>
            {(rows ?? []).map((row) => (
              <tr key={row.id}>
                <td>{row.rank ?? "—"}</td>
                <td>
                  <Link href={`/profile?id=${encodeURIComponent(row.id)}`} className="text-white">
                    {row.name}
                  </Link>
                </td>
                <td>{row.wins}</td>
                <td>{row.losses}</td>
                <td>{row.draws}</td>
                <td>{row.winRate}%</td>
                <td>{row.averagePower ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows && rows.length === 0 ? <p className="mt-4 text-[#b7aa96]">No signed-in champions yet.</p> : null}
        {!rows && !error ? <p className="mt-4 text-[#f0c14b]">Reading the standings...</p> : null}
      </section>
    </main>
  );
}
