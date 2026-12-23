"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { GoogleSignIn } from "@/components/GoogleSignIn";
import { getMe, logoutGoogle } from "@/lib/api";
import { clearAuth, readSession, readUser, saveAuth } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

export function SiteHeader() {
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
        .catch(() => {
          clearAuth();
          setUser(null);
        });
    }
    sync();
    window.addEventListener("mav-auth", sync);
    return () => window.removeEventListener("mav-auth", sync);
  }, []);

  async function signOut() {
    try {
      await logoutGoogle();
    } catch {
      // Local sign-out still clears the hall session.
    }
    clearAuth();
    setUser(null);
  }

  return (
    <header className="site-header">
      <Link href="/" className="display text-2xl tracking-[0.12em] text-[#f0c14b]">
        Power Auction
      </Link>
      <nav className="flex flex-wrap items-center justify-end gap-2 md:gap-3">
        <Link href="/leaderboard" className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
          Leaderboard
        </Link>
        {user ? (
          <>
            <Link href="/profile" className="profile-chip">
              {user.picture ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={user.picture} alt="" className="h-8 w-8 rounded-full object-cover" />
              ) : (
                <span className="grid h-8 w-8 place-items-center rounded-full bg-[#e10600] text-sm">{user.name.slice(0, 1)}</span>
              )}
              <span className="hidden sm:block">
                <span className="block text-sm text-white">{user.name}</span>
                <span className="block text-[10px] uppercase tracking-[0.16em] text-[#b7aa96]">
                  {user.rank ? `Rank ${user.rank}` : "Unranked"} · {user.wins} wins
                </span>
              </span>
            </Link>
            <button type="button" onClick={() => void signOut()} className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
              Sign out
            </button>
          </>
        ) : (
          <GoogleSignIn />
        )}
      </nav>
    </header>
  );
}
