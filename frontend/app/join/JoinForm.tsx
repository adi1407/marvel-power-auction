"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, useEffect, useRef, useState } from "react";
import { joinRoom, saveSeat } from "@/lib/api";
import { readUser } from "@/lib/auth";
import { extractRoomCode } from "@/lib/roomCode";
import type { SeatRole } from "@/lib/types";

export function JoinForm({ initialCode }: { initialCode: string }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nameRef = useRef<HTMLInputElement>(null);
  const linkedCode = extractRoomCode(searchParams.get("code") ?? "") || extractRoomCode(initialCode);
  const [draft, setDraft] = useState<string | null>(null);
  const [autoCode, setAutoCode] = useState("");
  const [name, setName] = useState("");
  const [seat, setSeat] = useState<SeatRole>("player");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const code = draft ?? (linkedCode || autoCode);
  const codeReady = code.length === 6;

  useEffect(() => {
    const user = readUser();
    if (user?.name) setName(user.name);
  }, []);

  useEffect(() => {
    if (linkedCode || draft) return;
    let cancelled = false;
    navigator.clipboard
      ?.readText?.()
      .then((text) => {
        const found = extractRoomCode(text);
        if (!cancelled && found) setAutoCode(found);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [draft, linkedCode]);

  useEffect(() => {
    if (codeReady) nameRef.current?.focus();
  }, [codeReady]);

  function takeCode(raw: string) {
    const found = extractRoomCode(raw);
    setDraft(found || raw.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 6));
  }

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
    <main className="page-shell max-w-xl">
      <Link href="/" className="text-sm uppercase tracking-[0.24em] text-[#f0c14b]">
        Back to hall
      </Link>
      <p className="mt-5 text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Invite gate</p>
      <h1 className="display mt-2 text-6xl text-white">Join a room</h1>
      <p className="mt-3 text-[#d8cbb6]">
        Enter the room code from the invite. Join as a champion, or watch if both seats are taken.
      </p>
      <form
        onSubmit={onSubmit}
        method="post"
        className="panel mt-8 space-y-5 rounded-3xl p-6"
        onPaste={(event) => {
          const text = event.clipboardData.getData("text");
          const found = extractRoomCode(text);
          if (!found) return;
          event.preventDefault();
          setDraft(found);
        }}
      >
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Room code</span>
          <input
            value={code}
            onChange={(event) => takeCode(event.target.value)}
            maxLength={6}
            autoCapitalize="characters"
            autoCorrect="off"
            spellCheck={false}
            className="field-input mt-2 tracking-[0.28em]"
          />
          {codeReady && draft === null ? (
            <span className="mt-2 block text-sm text-[#f0c14b]">Room code filled in automatically.</span>
          ) : null}
        </label>
        <label className="block">
          <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Your name</span>
          <input
            ref={nameRef}
            value={name}
            onChange={(event) => setName(event.target.value)}
            maxLength={24}
            className="field-input mt-2"
          />
        </label>
        <div className="grid grid-cols-2 gap-3">
          <button type="button" onClick={() => setSeat("player")} className={`rounded-full py-3 uppercase tracking-[0.14em] ${seat === "player" ? "btn-primary" : "btn-ghost"}`}>
            Join
          </button>
          <button type="button" onClick={() => setSeat("spectator")} className={`rounded-full py-3 uppercase tracking-[0.14em] ${seat === "spectator" ? "btn-primary" : "btn-ghost"}`}>
            Watch
          </button>
        </div>
        {error ? <p className="text-[#ff7a73]">{error}</p> : null}
        <button type="submit" disabled={busy || !codeReady || !name.trim()} className="btn-primary w-full rounded-full py-3 uppercase tracking-[0.16em] disabled:opacity-60">
          {busy ? "Joining..." : seat === "spectator" ? "Join as spectator" : "Join room"}
        </button>
      </form>
    </main>
  );
}
