"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { StatusPanel } from "@/components/StatusPanel";
import { getWeeklyCup } from "@/lib/api";
import { readUser } from "@/lib/auth";
import type { WeeklyCup } from "@/lib/types";

export default function WeeklyCupPage() {
  const [cup, setCup] = useState<WeeklyCup | null>(null);
  const [error, setError] = useState("");
  const [me, setMe] = useState<string | null>(null);

  useEffect(() => {
    setMe(readUser()?.id ?? null);
    getWeeklyCup()
      .then(setCup)
      .catch((err) => setError(err instanceof Error ? err.message : "Weekly cup unavailable"));
  }, []);

  return (
    <main className="page-shell">
      <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">This week in the hall</p>
      <h1 className="display mt-2 text-5xl text-white md:text-7xl">Weekly cup</h1>
      <p className="mt-3 max-w-2xl text-[#d8cbb6]">
        Same rank formula as the hall: battle wins, then both wins, then average selected power.
        {cup ? ` ${cup.weekStart} to ${cup.weekEnd}.` : ""}
      </p>
      {error ? (
        <section className="panel mt-6 rounded-3xl p-6">
          <p className="text-[#ff7a73]">{error}</p>
        </section>
      ) : null}
      {!cup && !error ? (
        <div className="mt-8 grid place-items-center">
          <StatusPanel message="Reading this week's cup..." />
        </div>
      ) : null}
      {cup ? (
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
                <th>Matches</th>
              </tr>
            </thead>
            <tbody>
              {cup.rows.map((row) => (
                <tr key={row.id} className={row.id === me ? "is-me" : undefined}>
                  <td>{row.rank ?? "—"}</td>
                  <td>
                    <Link href={`/profile?id=${encodeURIComponent(row.id)}`} className="rank-champion">
                      <span>
                        {row.name}
                        {row.titles?.length ? (
                          <small className="rank-titles">{row.titles.map((title) => title.label).join(" · ")}</small>
                        ) : null}
                      </span>
                    </Link>
                  </td>
                  <td>{row.wins}</td>
                  <td>{row.bothWins ?? 0}</td>
                  <td>{row.averagePower ?? "—"}</td>
                  <td>{row.losses}</td>
                  <td>{row.matches}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {cup.rows.length === 0 ? (
            <p className="px-2 py-6 text-[#b7aa96]">No ranked battles recorded this week yet.</p>
          ) : null}
        </section>
      ) : null}
    </main>
  );
}
