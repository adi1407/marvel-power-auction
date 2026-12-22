"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { createMatch } from "@/lib/api";

export default function PlayPage() {
  const router = useRouter();
  const [player1, setPlayer1] = useState("Player One");
  const [player2, setPlayer2] = useState("Player Two");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const match = await createMatch(player1, player2);
      router.push(`/match/${match.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the match");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col px-5 py-12">
      <Link href="/" className="text-sm uppercase tracking-[0.24em] text-[#f0c14b]">
        Back to hall
      </Link>
      <h1 className="display mt-4 text-6xl text-white">Enter the arena</h1>
      <p className="mt-3 text-[#d8cbb6]">
        Same screen, secret bids. Each roster caps at five heroes. Once one team is full, the rest of the pack goes to the rival.
      </p>
      <form onSubmit={onSubmit} className="panel mt-8 space-y-5 rounded-3xl p-6">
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
        {error ? <p className="text-[#ff7a73]">{error}</p> : null}
        <button
          type="submit"
          disabled={busy}
          className="btn-primary w-full rounded-full py-3 text-lg uppercase tracking-[0.18em] disabled:opacity-60"
        >
          {busy ? "Drawing the pack..." : "Deal ten heroes"}
        </button>
      </form>
    </main>
  );
}
