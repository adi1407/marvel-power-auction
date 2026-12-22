"use client";

import { motion } from "framer-motion";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { tossFace } from "@/lib/initials";
import type { PlayerId } from "@/lib/types";

export function CoinFlip({
  p1Name,
  p2Name,
  winner,
  reduceMotion,
  onSettled,
  children,
}: {
  p1Name: string;
  p2Name: string;
  winner: PlayerId;
  reduceMotion: boolean | null;
  onSettled?: () => void;
  children: (settled: boolean) => ReactNode;
}) {
  const p1Face = tossFace(p1Name, p2Name);
  const p2Face = tossFace(p2Name, p1Name);
  const landOnBack = winner === "p2";
  const [phase, setPhase] = useState<"ready" | "flipping" | "settled">("ready");
  const visualPhase = reduceMotion ? "settled" : phase;
  const settledRef = useRef(onSettled);

  useEffect(() => {
    settledRef.current = onSettled;
  }, [onSettled]);

  useEffect(() => {
    if (reduceMotion) {
      const done = window.setTimeout(() => settledRef.current?.(), 400);
      return () => window.clearTimeout(done);
    }
    const start = window.setTimeout(() => setPhase("flipping"), 1100);
    const done = window.setTimeout(() => {
      setPhase("settled");
      settledRef.current?.();
    }, 3400);
    return () => {
      window.clearTimeout(start);
      window.clearTimeout(done);
    };
  }, [winner, p1Name, p2Name, reduceMotion]);

  const spin = visualPhase === "flipping" ? 1800 + (landOnBack ? 180 : 0) : visualPhase === "settled" && landOnBack ? 180 : 0;
  const winnerName = winner === "p1" ? p1Name : p2Name;
  const winnerFace = winner === "p1" ? p1Face : p2Face;

  return (
    <div className="text-center">
      <p className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Coin toss · 50 / 50</p>
      <div className="mt-4 flex items-center justify-center gap-6">
        <div>
          <p className="text-[10px] uppercase tracking-[0.2em] text-[#b7aa96]">{p1Name}</p>
          <p className="display text-4xl text-[#f0c14b]">{p1Face}</p>
        </div>
        <div className="coin-scene">
          <motion.div
            className="coin-flip"
            animate={
              reduceMotion
                ? { rotateY: landOnBack ? 180 : 0, y: 0 }
                : visualPhase === "flipping"
                  ? { rotateY: spin, y: [0, -78, -18, -64, 0], rotateX: [0, 18, -10, 8, 0] }
                  : { rotateY: spin, y: 0, rotateX: 0 }
            }
            transition={visualPhase === "flipping" ? { duration: 2.15, ease: [0.12, 0.7, 0.2, 1] } : { duration: 0.35 }}
          >
            <div className="coin-face coin-front">{p1Face}</div>
            <div className="coin-face coin-back">{p2Face}</div>
          </motion.div>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-[0.2em] text-[#b7aa96]">{p2Name}</p>
          <p className="display text-4xl text-[#ff6b63]">{p2Face}</p>
        </div>
      </div>
      <p className="display mt-4 text-3xl text-white">
        {visualPhase === "ready" ? "Both initials are on the coin" : visualPhase === "flipping" ? "The coin is in the air" : `${winnerFace} wins the toss`}
      </p>
      <p className="mt-1 text-sm text-[#d8cbb6]">
        {visualPhase === "settled" ? `${winnerName} takes the call.` : "Each champion has an equal chance."}
      </p>
      {children(visualPhase === "settled")}
    </div>
  );
}
