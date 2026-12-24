"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getMe } from "@/lib/api";
import { readSession, readUser, saveAuth } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

export function HallStrip() {
  const [user, setUser] = useState<UserProfile | null>(null);

  useEffect(() => {
    function sync() {
      setUser(readUser());
      const token = readSession();
      if (!token) return;
      void getMe()
        .then((profile) => {
          saveAuth(token, profile, false);
          setUser(profile);
        })
        .catch(() => undefined);
    }
    sync();
    window.addEventListener("mav-auth", sync);
    return () => window.removeEventListener("mav-auth", sync);
  }, []);

  if (!user) return null;

  return (
    <section className="panel hall-strip">
      <div className="flex min-w-0 items-center gap-4">
        {user.picture ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={user.picture} alt="" className="h-14 w-14 rounded-full object-cover ring-2 ring-[#f0c14b]/40" />
        ) : (
          <span className="grid h-14 w-14 place-items-center rounded-full bg-[#e10600] text-2xl">{user.name.slice(0, 1)}</span>
        )}
        <div className="min-w-0">
          <p className="text-xs uppercase tracking-[0.28em] text-[#f0c14b]">Champion hall</p>
          <h2 className="display mt-1 truncate text-3xl text-white">{user.name}</h2>
          <p className="text-sm text-[#b7aa96]">
            {user.rank ? `Rank ${user.rank}` : "Unranked"} · {user.matches} matches · {user.wins} wins · {user.bothWins ?? 0} both wins · {user.averagePower ?? "—"} avg · {user.winRate}%
          </p>
        </div>
      </div>
      <div className="flex flex-wrap gap-2">
        <Link href="/profile" className="btn-primary rounded-full px-5 py-2 text-sm uppercase tracking-[0.16em]">
          Dashboard
        </Link>
        <Link href="/play" className="btn-ghost rounded-full px-5 py-2 text-sm uppercase tracking-[0.16em]">
          Play
        </Link>
        <Link href="/join" className="btn-ghost rounded-full px-5 py-2 text-sm uppercase tracking-[0.16em]">
          Join
        </Link>
      </div>
    </section>
  );
}
