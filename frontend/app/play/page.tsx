"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { createRoom, saveSeat } from "@/lib/api";
import { invitePath } from "@/lib/roomCode";

export default function PlayPage() {
  const router = useRouter();
  const [player1, setPlayer1] = useState("Player One");
  const [player2, setPlayer2] = useState("Player Two");
  const [host, setHost] = useState("Player One");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function startLocal(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await createRoom("local", player1, player2);
      saveSeat(created.room.code, created.token);
      router.push(`/room/${created.room.code}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the match");
      setBusy(false);
    }
  }

  async function startOnline(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await createRoom("online", host);
      saveSeat(created.room.code, created.token);
      try {
        await navigator.clipboard.writeText(`${window.location.origin}${invitePath(created.room.code)}`);
      } catch {
        // The lobby copies the invite link again if the browser blocks this write.
      }
      router.push(`/room/${created.room.code}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the room");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-5 py-12">
      <Link href="/" className="text-sm uppercase tracking-[0.24em] text-[#f0c14b]">
        Back to hall
      </Link>
      <h1 className="display mt-4 text-6xl text-white">Enter the arena</h1>
      <p className="mt-3 text-[#d8cbb6]">
        Play on one screen, or open a room code for another device. Two champions draft. Up to three spectators can watch.
        Card ratings stay sealed until the verdict.
      </p>

      <form onSubmit={startLocal} className="panel mt-8 space-y-5 rounded-3xl p-6">
        <h2 className="display text-3xl text-white">Same device</h2>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Champion One</span>
          <input
            value={player1}
            onChange={(event) => setPlayer1(event.target.value)}
            maxLength={24}
            className="mt-2 w-full rounded-2xl border border-white/10 bg-black/40 px-4 py-3 text-lg outline-none focus:border-[#f0c14b]"
          />
        </label>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Champion Two</span>
          <input
            value={player2}
            onChange={(event) => setPlayer2(event.target.value)}
            maxLength={24}
            className="mt-2 w-full rounded-2xl border border-white/10 bg-black/40 px-4 py-3 text-lg outline-none focus:border-[#f0c14b]"
          />
        </label>
        <button type="submit" disabled={busy} className="btn-primary w-full rounded-full py-3 text-lg uppercase tracking-[0.18em] disabled:opacity-60">
          {busy ? "Opening the room..." : "Deal on this device"}
        </button>
      </form>

      <form onSubmit={startOnline} className="panel mt-5 space-y-5 rounded-3xl p-6">
        <h2 className="display text-3xl text-white">Different devices</h2>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Your champion name</span>
          <input
            value={host}
            onChange={(event) => setHost(event.target.value)}
            maxLength={24}
            className="mt-2 w-full rounded-2xl border border-white/10 bg-black/40 px-4 py-3 text-lg outline-none focus:border-[#f0c14b]"
          />
        </label>
        <button type="submit" disabled={busy} className="btn-ghost w-full rounded-full py-3 text-lg uppercase tracking-[0.18em] disabled:opacity-60">
          Create a room code
        </button>
      </form>

      <Link href="/join" className="btn-ghost mt-5 rounded-full py-3 text-center text-lg uppercase tracking-[0.18em]">
        Join with a code
      </Link>
      {error ? <p className="mt-4 text-[#ff7a73]">{error}</p> : null}
    </main>
  );
}
