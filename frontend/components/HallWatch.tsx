"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { getHallAlerts, getLeaderboard } from "@/lib/api";
import { readUser } from "@/lib/auth";
import { ensureNotifyPermission, pingHall } from "@/lib/notify";
import { playCue, unlockAudio } from "@/lib/sound";
import type { HallAlert } from "@/lib/types";

const RANK_KEY = "mav-rank1-id";
const ALERT_KEY = "mav-alert-id";

export function HallWatch() {
  const [banner, setBanner] = useState<HallAlert | null>(null);
  const seen = useRef(0);

  useEffect(() => {
    const stored = Number(sessionStorage.getItem(ALERT_KEY) || "0");
    seen.current = Number.isFinite(stored) ? stored : 0;
    void ensureNotifyPermission();

    async function tick() {
      const me = readUser();
      try {
        const board = await getLeaderboard();
        const leader = board.find((row) => row.rank === 1);
        if (leader) {
          const previous = localStorage.getItem(RANK_KEY);
          if (previous && previous !== leader.id) {
            unlockAudio();
            playCue("horn");
            pingHall("Hall horn", `${leader.name} is now rank 1.`);
            setBanner({
              id: Date.now(),
              kind: "rank",
              title: "Hall horn",
              body: `${leader.name} took rank 1.`,
              roomCode: null,
            });
          }
          localStorage.setItem(RANK_KEY, leader.id);
        }
      } catch {
        // Rank watch stays quiet if the hall is briefly unreachable.
      }

      try {
        const alerts = await getHallAlerts(seen.current);
        const bootKey = "mav-alert-boot";
        if (sessionStorage.getItem(bootKey) !== "1") {
          sessionStorage.setItem(bootKey, "1");
          if (alerts.length) {
            seen.current = Math.max(...alerts.map((alert) => alert.id));
            sessionStorage.setItem(ALERT_KEY, String(seen.current));
          }
        } else {
          for (const alert of alerts) {
            if (alert.id <= seen.current) continue;
            if (me && alert.actorId === me.id) continue;
            seen.current = alert.id;
            sessionStorage.setItem(ALERT_KEY, String(alert.id));
            pingHall(alert.title, alert.body);
            setBanner(alert);
          }
        }
      } catch {
        // Rival-room watch retries on the next tick.
      }
    }

    void tick();
    const timer = window.setInterval(() => {
      void tick();
    }, 8000);
    return () => window.clearInterval(timer);
  }, []);

  if (!banner) return null;

  return (
    <div className="hall-watch panel">
      <p className="text-xs uppercase tracking-[0.22em] text-[#f0c14b]">{banner.title}</p>
      <p className="mt-1 text-sm text-white">{banner.body}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {banner.roomCode ? (
          <Link href={`/join?code=${banner.roomCode}`} className="btn-primary rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
            Join room
          </Link>
        ) : null}
        <button type="button" className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]" onClick={() => setBanner(null)}>
          Dismiss
        </button>
      </div>
    </div>
  );
}
