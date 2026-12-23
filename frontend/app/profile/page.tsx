"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { getMe, getProfile } from "@/lib/api";
import { readUser } from "@/lib/auth";
import type { UserProfile } from "@/lib/types";

function ProfileBody() {
  const params = useSearchParams();
  const requested = params.get("id");
  const [user, setUser] = useState<UserProfile | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const local = readUser();
    const load = requested ? getProfile(requested) : local ? getMe() : Promise.reject(new Error("Sign in with Google to open your profile"));
    load.then(setUser).catch((err) => setError(err instanceof Error ? err.message : "Profile unavailable"));
  }, [requested]);

  if (error) {
    return (
      <main className="page-shell">
        <p className="text-[#ff7a73]">{error}</p>
        <Link href="/" className="mt-4 inline-block text-[#f0c14b]">
          Back to hall
        </Link>
      </main>
    );
  }

  if (!user) {
    return <main className="grid flex-1 place-items-center text-[#f0c14b]">Reading the profile...</main>;
  }

  const stats = [
    ["Rank", user.rank ?? "—"],
    ["Wins", user.wins],
    ["Losses", user.losses],
    ["Draws", user.draws],
    ["Matches", user.matches],
    ["Win rate", `${user.winRate}%`],
    ["Avg power", user.averagePower ?? "—"],
  ];

  return (
    <main className="page-shell">
      <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Champion profile</p>
      <div className="mt-4 flex flex-wrap items-center gap-4">
        {user.picture ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={user.picture} alt="" className="h-20 w-20 rounded-full object-cover" />
        ) : null}
        <div>
          <h1 className="display text-5xl text-white md:text-7xl">{user.name}</h1>
          <p className="text-[#d8cbb6]">{user.email}</p>
        </div>
      </div>
      <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map(([label, value]) => (
          <div key={label} className="panel rounded-3xl p-5">
            <p className="text-xs uppercase tracking-[0.2em] text-[#b7aa96]">{label}</p>
            <p className="display mt-2 text-4xl text-[#f0c14b]">{value}</p>
          </div>
        ))}
      </section>
    </main>
  );
}

export default function ProfilePage() {
  return (
    <Suspense fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">Reading the profile...</main>}>
      <ProfileBody />
    </Suspense>
  );
}
