"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { beatPresence, getPresence } from "@/lib/api";
import { readSession, readUser } from "@/lib/auth";
import type { PresenceRow } from "@/lib/types";

const LOOKING_KEY = "mav-looking";

export function HallPresence({ compact = false }: { compact?: boolean }) {
  const [rows, setRows] = useState<PresenceRow[]>([]);
  const [looking, setLooking] = useState(false);
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    setLooking(localStorage.getItem(LOOKING_KEY) === "1");
    setSignedIn(Boolean(readSession() && readUser()));

    async function tick() {
      const token = readSession();
      const wantLook = localStorage.getItem(LOOKING_KEY) === "1";
      try {
        const next = token ? await beatPresence(wantLook) : await getPresence();
        setRows(next);
      } catch {
        try {
          setRows(await getPresence());
        } catch {
          setRows([]);
        }
      }
    }

    void tick();
    const timer = window.setInterval(() => {
      void tick();
    }, 12000);
    return () => window.clearInterval(timer);
  }, []);

  async function toggleLooking() {
    const next = !looking;
    setLooking(next);
    localStorage.setItem(LOOKING_KEY, next ? "1" : "0");
    if (!readSession()) return;
    try {
      setRows(await beatPresence(next));
    } catch {
      // Presence retries on the next heartbeat.
    }
  }

  const online = rows;
  const waiting = rows.filter((row) => row.looking);

  return (
    <section className={`panel rounded-3xl ${compact ? "p-5" : "p-6"}`}>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-[0.28em] text-[#f0c14b]">Hall presence</p>
          <h2 className="display mt-1 text-3xl text-white">Who is here</h2>
        </div>
        {signedIn ? (
          <button type="button" onClick={() => void toggleLooking()} className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
            {looking ? "Looking for a room" : "Mark me looking"}
          </button>
        ) : null}
      </div>
      <p className="mt-2 text-sm text-[#b7aa96]">
        {online.length ? `${online.length} online` : "No champions checked in yet."}
        {waiting.length ? ` · ${waiting.length} looking for a room` : ""}
      </p>
      <ul className="presence-list mt-4">
        {online.map((row) => (
          <li key={row.id} className="presence-row">
            <Link href={`/profile?id=${encodeURIComponent(row.id)}`} className="text-white">
              {row.name}
              {row.friend ? " · friend" : ""}
              {row.rank ? ` · rank ${row.rank}` : ""}
            </Link>
            <span className="text-sm text-[#b7aa96]">
              {row.looking ? (row.roomCode ? `Room ${row.roomCode}` : "Looking") : "Online"}
            </span>
            {row.roomCode ? (
              <Link href={`/join?code=${row.roomCode}`} className="text-xs uppercase tracking-[0.16em] text-[#f0c14b]">
                Join
              </Link>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  );
}
