"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { createRoom, saveSeat, startRoom } from "@/lib/api";
import { readUser } from "@/lib/auth";
import { invitePath } from "@/lib/roomCode";

export default function PlayPage() {
  const router = useRouter();
  const pathname = usePathname();
  const [player1, setPlayer1] = useState("Player One");
  const [player2, setPlayer2] = useState("Player Two");
  const [host, setHost] = useState("Player One");
  const [solo, setSolo] = useState("Player One");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const user = readUser();
    if (user?.name) {
      setPlayer1(user.name);
      setHost(user.name);
      setSolo(user.name);
    }
    setBusy(false);
    setError("");
    function reset() {
      setBusy(false);
    }
    window.addEventListener("pageshow", reset);
    window.addEventListener("focus", reset);
    return () => {
      window.removeEventListener("pageshow", reset);
      window.removeEventListener("focus", reset);
    };
  }, [pathname]);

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

  async function startComputer(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await createRoom("computer", solo);
      saveSeat(created.room.code, created.token);
      await startRoom(created.room.code, created.token);
      router.push(`/room/${created.room.code}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the computer match");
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
    <main className="page-shell">
      <Link href="/" className="text-sm uppercase tracking-[0.24em] text-[#f0c14b]">
        Back to hall
      </Link>
      <p className="mt-5 text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Create a draft</p>
      <h1 className="display mt-2 text-6xl text-white">Enter the arena</h1>
      <p className="mt-3 text-[#d8cbb6]">
        Open a same-device draft, face the computer, or create a room code for another device. Joining an invite stays on the Join page.
      </p>

      <form onSubmit={startLocal} className="panel mt-8 space-y-5 rounded-3xl p-6">
        <h2 className="display text-3xl text-white">Same device</h2>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Champion One</span>
          <input value={player1} onChange={(event) => setPlayer1(event.target.value)} maxLength={24} className="field-input mt-2" />
        </label>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Champion Two</span>
          <input value={player2} onChange={(event) => setPlayer2(event.target.value)} maxLength={24} className="field-input mt-2" />
        </label>
        <button type="submit" disabled={busy} className="btn-primary w-full rounded-full py-3 text-lg uppercase tracking-[0.18em] disabled:opacity-60">
          {busy ? "Opening the room..." : "Deal on this device"}
        </button>
      </form>

      <form onSubmit={startComputer} className="panel mt-5 space-y-5 rounded-3xl p-6">
        <h2 className="display text-3xl text-white">Vs computer</h2>
        <p className="text-sm text-[#b7aa96]">Unranked practice. The computer raises, skips, and battles on the same open auction clock.</p>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Your champion name</span>
          <input value={solo} onChange={(event) => setSolo(event.target.value)} maxLength={24} className="field-input mt-2" />
        </label>
        <button type="submit" disabled={busy} className="btn-ghost w-full rounded-full py-3 text-lg uppercase tracking-[0.18em] disabled:opacity-60">
          Play the computer
        </button>
      </form>

      <form onSubmit={startOnline} className="panel mt-5 space-y-5 rounded-3xl p-6">
        <h2 className="display text-3xl text-white">Different devices</h2>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Your champion name</span>
          <input value={host} onChange={(event) => setHost(event.target.value)} maxLength={24} className="field-input mt-2" />
        </label>
        <button type="submit" disabled={busy} className="btn-ghost w-full rounded-full py-3 text-lg uppercase tracking-[0.18em] disabled:opacity-60">
          Create a room code
        </button>
      </form>

      <p className="mt-5 text-sm text-[#b7aa96]">
        Have a room code already?{" "}
        <Link href="/join" className="text-[#f0c14b]">
          Open the join gate
        </Link>
        .
      </p>
      {error ? <p className="mt-4 text-[#ff7a73]">{error}</p> : null}
    </main>
  );
}
