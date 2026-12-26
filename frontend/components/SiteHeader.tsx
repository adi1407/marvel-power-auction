"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { GoogleSignIn } from "@/components/GoogleSignIn";
import { getMe, logoutGoogle } from "@/lib/api";
import { clearAuth, readSession, readUser, saveAuth } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

const NAV = [
  { href: "/play", label: "Play" },
  { href: "/join", label: "Join" },
  { href: "/leaderboard", label: "Ranks" },
  { href: "/cup", label: "Cup" },
];

export function SiteHeader() {
  const pathname = usePathname();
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
      <Link href="/" className="brand-mark">
        <span className="brand-kicker">Marvel</span>
        <span className="display text-2xl tracking-[0.12em] text-[#f0c14b]">Power Auction</span>
      </Link>
      <nav className="site-nav">
        {NAV.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`nav-link ${pathname === item.href || pathname.startsWith(`${item.href}/`) ? "is-active" : ""}`}
          >
            {item.label}
          </Link>
        ))}
        {user ? (
          <>
            <Link href="/profile" className={`profile-chip ${pathname.startsWith("/profile") ? "is-active" : ""}`}>
              {user.picture ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={user.picture} alt="" className="h-9 w-9 rounded-full object-cover" />
              ) : (
                <span className="grid h-9 w-9 place-items-center rounded-full bg-[#e10600] text-sm">{user.name.slice(0, 1)}</span>
              )}
              <span className="min-w-0">
                <span className="block truncate text-sm text-white">{user.name}</span>
                <span className="block text-[10px] uppercase tracking-[0.16em] text-[#b7aa96]">
                  {user.rank ? `Rank ${user.rank}` : "Unranked"} · {user.wins} wins · {user.matches} played
                </span>
              </span>
            </Link>
            <button type="button" onClick={() => void signOut()} className="nav-link">
              Sign out
            </button>
          </>
        ) : (
          <div className="google-slot">
            <GoogleSignIn />
          </div>
        )}
      </nav>
    </header>
  );
}
