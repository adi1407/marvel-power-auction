"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { MarvelCard } from "@/components/MarvelCard";
import { StatusScreen } from "@/components/StatusPanel";
import { battleSeenKey, getRoom, getVerdict, joinRoom, rematchRoom, saveSeat, readSeat } from "@/lib/api";
import { playCue, unlockAudio } from "@/lib/sound";
import type { PublicPlayer, RoomState, Verdict } from "@/lib/types";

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
              showForm
            />
          ))
        )}
      </div>
    </section>
  );
}

export function ResultView({ matchId }: { matchId: string }) {
  const router = useRouter();
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [room, setRoom] = useState<RoomState | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getVerdict(matchId)
      .then((next) => {
        setVerdict(next);
        unlockAudio();
        playCue("walkout");
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Verdict unavailable"));
  }, [matchId]);

  useEffect(() => {
    const token = readSeat(matchId);
    let cancelled = false;
    function tick() {
      getRoom(matchId, token)
        .then((next) => {
          if (cancelled) return;
          setRoom(next);
          if (next.match?.battle && sessionStorage.getItem(battleSeenKey(matchId)) !== "1") {
            router.replace(`/room/${matchId}`);
          }
        })
        .catch(() => undefined);
    }
    tick();
    const timer = window.setInterval(tick, 2000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [matchId, router]);

  async function openRematch() {
    const token = readSeat(matchId);
    if (!token) {
      setError("This seat expired. Create a new room from Play.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      if (room?.viewer.isHost) {
        const created = await rematchRoom(matchId, token);
        saveSeat(created.room.code, created.token);
        router.push(`/room/${created.room.code}`);
        return;
      }
      if (room?.rematchCode && room.viewer.name) {
        const joined = await joinRoom(room.rematchCode, room.viewer.name, room.viewer.role ?? "player");
        saveSeat(joined.room.code, joined.token);
        router.push(`/room/${joined.room.code}`);
        return;
      }
      setError("Waiting for the host to open the rematch.");
      setBusy(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open the rematch");
      setBusy(false);
    }
  }

  if (error && !verdict) {
    return (
      <main className="page-shell">
        <section className="panel rounded-3xl p-6">
          <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Final verdict</p>
          <h1 className="display mt-2 text-5xl text-white">Match closed</h1>
          <p className="mt-4 text-[#ff7a73]">{error}</p>
          <p className="mt-3 text-[#d8cbb6]">Unranked computer practice does not change the hall.</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/play" className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              Create a new room
            </Link>
            <Link href="/" className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
              Return to hall
            </Link>
          </div>
        </section>
      </main>
    );
  }

  if (!verdict) {
    return <StatusScreen message="The hall is reading the field..." />;
  }

  const p1 = verdict.players.find((player) => player.id === "p1")!;
  const p2 = verdict.players.find((player) => player.id === "p2")!;
  const battle = room?.match?.battle ?? null;
  const bothName = verdict.bothWinner === "p1" ? p1.name : verdict.bothWinner === "p2" ? p2.name : null;
  const survivors = battle
    ? [...(battle.fighters.p1 ?? []), ...(battle.fighters.p2 ?? [])].filter((fighter) => !fighter.fallen)
    : [];
  const canRematch = Boolean(room?.viewer.isHost || room?.rematchCode);
  const rematchLabel = room?.viewer.isHost ? "Rematch" : room?.rematchCode ? "Join rematch" : "Waiting for rematch";
  const slots = verdict.players.flatMap((player) => player.team.map((slot) => ({ player, slot })));
  const biggest = slots.reduce<(typeof slots)[number] | null>(
    (best, item) => (!best || item.slot.paid > best.slot.paid ? item : best),
    null,
  );
  const steal = slots
    .filter((item) => item.slot.paid === 0)
    .reduce<(typeof slots)[number] | null>(
      (best, item) => (!best || (item.slot.character.power ?? 0) > (best.slot.character.power ?? 0) ? item : best),
      null,
    );
  const closestCash = Math.abs(p1.cash - p2.cash);

  return (
    <main className="page-shell">
      <p className="text-xs uppercase tracking-[0.36em] text-[#f0c14b]">Final verdict</p>
      <h1 className="display mt-2 text-5xl text-white md:text-7xl">{verdict.headline}</h1>
      <div className="mt-5 flex flex-wrap gap-3 text-sm uppercase tracking-[0.16em] text-[#d8cbb6]">
        <span className="rounded-full border border-[#f0c14b]/30 px-4 py-2">
          Battle winner: {verdict.draw ? "Draw" : verdict.winner === "p1" ? p1.name : p2.name}
        </span>
        <span className="rounded-full border border-[#f0c14b]/30 px-4 py-2">
          Draft averages: {verdict.averages.p1 ?? "—"} / {verdict.averages.p2 ?? "—"}
        </span>
        <span className="rounded-full border border-[#f0c14b]/30 px-4 py-2">
          {bothName ? `Both win: ${bothName}` : "Both win: none"}
        </span>
        {battle ? (
          <span className="rounded-full border border-[#f0c14b]/30 px-4 py-2">{battle.clashes.length} clashes</span>
        ) : null}
      </div>
      {battle ? (
        <p className="mt-3 text-[#d8cbb6]">
          Survivors: {survivors.length ? survivors.map((fighter) => `${fighter.name} (${fighter.hp} HP)`).join(", ") : "none"}.
        </p>
      ) : null}
      <section className="panel mt-6 rounded-3xl p-6">
        <h2 className="display text-4xl text-white">Match highlights</h2>
        <div className="gold-line my-4" />
        <ul className="space-y-3 text-[#e8dcc8]">
          <li>
            Biggest bid:{" "}
            {biggest ? `${biggest.player.name} paid $${biggest.slot.paid} for ${biggest.slot.character.form || biggest.slot.character.name}` : "none"}
          </li>
          <li>
            Cheapest steal: {steal ? `${steal.player.name} claimed ${steal.slot.character.form || steal.slot.character.name} for $0` : "none"}
          </li>
          <li>
            Closest leftover cash: {p1.name} ${p1.cash} · {p2.name} ${p2.cash} · gap ${closestCash}
          </li>
        </ul>
        {steal ? (
          <div className="steal-highlight mt-5">
            <p className="text-xs uppercase tracking-[0.22em] text-[#f0c14b]">Skip-steal highlight</p>
            <p className="mt-2 text-white">
              {steal.player.name} took {steal.slot.character.form || steal.slot.character.name} for $0
              {steal.slot.character.power != null ? ` · ${steal.slot.character.power} power` : ""}.
            </p>
            <div className="mt-4 max-w-xs">
              <MarvelCard hero={steal.slot.character} variant="mini" owner={steal.player.name} paid={0} showRating showForm />
            </div>
          </div>
        ) : null}
      </section>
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
      {error ? <p className="mt-4 text-[#ff7a73]">{error}</p> : null}
      <section className="panel mt-8 rounded-3xl p-6">
        <p className="text-xs uppercase tracking-[0.28em] text-[#f0c14b]">After the battle</p>
        <h2 className="display mt-2 text-4xl text-white">Rematch or open a new room</h2>
        <p className="mt-2 text-[#d8cbb6]">
          The host can start a rematch from here. Creating another room no longer needs a page refresh.
        </p>
        <div className="result-actions mt-5">
          <button
            type="button"
            disabled={busy || (!room?.viewer.isHost && !room?.rematchCode)}
            onClick={() => void openRematch()}
            className="btn-primary rounded-full px-7 py-3 uppercase tracking-[0.18em] disabled:opacity-50"
          >
            {busy ? "Opening rematch..." : rematchLabel}
          </button>
          <Link href="/play" className="btn-ghost rounded-full px-7 py-3 uppercase tracking-[0.18em]">
            Create a new room
          </Link>
          <Link href="/" className="btn-ghost rounded-full px-7 py-3 uppercase tracking-[0.18em]">
            Return to hall
          </Link>
        </div>
        {!canRematch && room && !room.viewer.isHost ? (
          <p className="mt-3 text-sm text-[#b7aa96]">The host can open a rematch. This page updates when the new room is ready.</p>
        ) : null}
      </section>
    </main>
  );
}
