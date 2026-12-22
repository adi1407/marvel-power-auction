"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { joinRoom, saveSeat } from "@/lib/api";
import type { SeatRole } from "@/lib/types";

export function JoinForm({ initialCode }: { initialCode: string }) {
  const router = useRouter();
  const [code, setCode] = useState(initialCode);
  const [name, setName] = useState("");
  const [seat, setSeat] = useState<SeatRole>("player");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const joined = await joinRoom(code, name, seat);
      saveSeat(joined.room.code, joined.token);
      router.push(`/room/${joined.room.code}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not join that room");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col px-5 py-12">
      <Link href="/play" className="text-sm uppercase tracking-[0.24em] text-[#f0c14b]">
        Back to arena
      </Link>
      <h1 className="display mt-4 text-6xl text-white">Join a room</h1>
      <p className="mt-3 text-[#d8cbb6]">
        Join only with the shared room code. Two champions play. If those seats are taken, enter as one of three spectators.
      </p>
      <form onSubmit={onSubmit} method="post" className="panel mt-8 space-y-5 rounded-3xl p-6">
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Room code</span>
          <input
            value={code}
            onChange={(event) => setCode(event.target.value.toUpperCase())}
            maxLength={6}
            className="mt-2 w-full rounded-2xl border border-white/10 bg-black/40 px-4 py-3 text-lg tracking-[0.28em] outline-none focus:border-[#f0c14b]"
          />
        </label>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Your name</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            maxLength={24}
            className="mt-2 w-full rounded-2xl border border-white/10 bg-black/40 px-4 py-3 text-lg outline-none focus:border-[#f0c14b]"
          />
        </label>
        <div className="flex gap-3">
          <button type="button" onClick={() => setSeat("player")} className={`flex-1 rounded-full py-3 uppercase tracking-[0.14em] ${seat === "player" ? "btn-primary" : "btn-ghost"}`}>
            Play
          </button>
          <button type="button" onClick={() => setSeat("spectator")} className={`flex-1 rounded-full py-3 uppercase tracking-[0.14em] ${seat === "spectator" ? "btn-primary" : "btn-ghost"}`}>
            Spectate
          </button>
        </div>
        {error ? <p className="text-[#ff7a73]">{error}</p> : null}
        <button type="submit" disabled={busy} className="btn-primary w-full rounded-full py-3 uppercase tracking-[0.16em] disabled:opacity-60">
          {busy ? "Joining..." : "Enter room"}
        </button>
      </form>
    </main>
  );
}
