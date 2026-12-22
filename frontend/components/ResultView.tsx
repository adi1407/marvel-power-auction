"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { MarvelCard } from "@/components/MarvelCard";
import { getVerdict } from "@/lib/api";
import type { PublicPlayer, Verdict } from "@/lib/types";

function RosterColumn({
  player,
  average,
  winner,
}: {
  player: PublicPlayer;
  average: number | null;
  winner: boolean;
}) {
  return (
    <section className={`panel rounded-3xl p-5 ${winner ? "ring-2 ring-[#f0c14b]" : ""}`}>
      <p className="text-xs uppercase tracking-[0.22em] text-[#b7aa96]">{winner ? "Victor" : "Challenger"}</p>
      <h2 className="display text-4xl text-white">{player.name}</h2>
      <div className="mt-2 flex items-end gap-3">
        <span className="display text-6xl text-[#f0c14b]">{average ?? "—"}</span>
        <span className="pb-2 uppercase tracking-[0.18em] text-[#b7aa96]">avg power</span>
      </div>
      <p className="text-sm text-[#b7aa96]">
        {player.team.length} {player.team.length === 1 ? "hero" : "heroes"} · ${player.cash} left
      </p>
      <div className="mt-4 flex flex-wrap gap-3">
        {player.team.length === 0 ? (
          <p className="text-sm text-[#b7aa96]">No cards claimed.</p>
        ) : (
          player.team.map((slot) => (
            <MarvelCard
              key={slot.character.id}
              hero={slot.character}
              variant="mini"
              owner={player.name}
              paid={slot.paid}
              showRating
            />
          ))
        )}
      </div>
    </section>
  );
}

export function ResultView({ matchId }: { matchId: string }) {
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getVerdict(matchId)
      .then(setVerdict)
      .catch((err) => setError(err instanceof Error ? err.message : "Verdict unavailable"));
  }, [matchId]);

  if (error) {
    return (
      <main className="mx-auto max-w-xl px-5 py-16">
        <p className="text-[#ff7a73]">{error}</p>
        <Link href="/play" className="mt-4 inline-block text-[#f0c14b]">
          Draft again
        </Link>
      </main>
    );
  }

  if (!verdict) {
    return <main className="grid flex-1 place-items-center text-[#f0c14b]">The hall is reading the field...</main>;
  }

  const p1 = verdict.players.find((player) => player.id === "p1")!;
  const p2 = verdict.players.find((player) => player.id === "p2")!;

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-4 py-8 md:px-6">
      <p className="text-xs uppercase tracking-[0.36em] text-[#f0c14b]">Final verdict</p>
      <h1 className="display mt-2 text-5xl text-white md:text-7xl">{verdict.headline}</h1>
      <div className="mt-8 grid gap-4 md:grid-cols-2">
        <RosterColumn player={p1} average={verdict.averages.p1} winner={verdict.winner === "p1"} />
        <RosterColumn player={p2} average={verdict.averages.p2} winner={verdict.winner === "p2"} />
      </div>
      <section className="panel mt-6 rounded-3xl p-6">
        <h2 className="display text-4xl text-white">Why this ruling</h2>
        <div className="gold-line my-4" />
        <ul className="space-y-3 text-[#e8dcc8]">
          {verdict.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      </section>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/play" className="btn-primary rounded-full px-7 py-3 uppercase tracking-[0.18em]">
          Draft again
        </Link>
        <Link href="/" className="btn-ghost rounded-full px-7 py-3 uppercase tracking-[0.18em]">
          Return to hall
        </Link>
      </div>
    </main>
  );
}
