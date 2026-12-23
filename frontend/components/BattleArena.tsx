"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useEffect, useMemo, useRef, useState } from "react";
import { MarvelCard } from "@/components/MarvelCard";
import type { BattleClash, BattleFighter, Character, MatchState, PlayerId, PublicPlayer } from "@/lib/types";

type Step = "enter" | "strike" | "settle" | "done";

function playerById(match: MatchState, id: PlayerId) {
  return match.players.find((player) => player.id === id)!;
}

function heroOf(player: PublicPlayer, heroId: string | null | undefined): Character | null {
  if (!heroId) return null;
  return player.team.find((slot) => slot.character.id === heroId)?.character ?? null;
}

function startHp(fighters: BattleFighter[]) {
  return Object.fromEntries(fighters.map((fighter) => [fighter.heroId, fighter.maxHp]));
}

export function BattleArena({
  match,
  onFinished,
}: {
  match: MatchState;
  onFinished: () => void;
}) {
  const reduceMotion = useReducedMotion();
  const battle = match.battle!;
  const p1 = playerById(match, "p1");
  const p2 = playerById(match, "p2");
  const [clashIndex, setClashIndex] = useState(0);
  const [step, setStep] = useState<Step>("enter");
  const [speed, setSpeed] = useState(1);
  const finishedRef = useRef(false);
  const onFinishedRef = useRef(onFinished);
  onFinishedRef.current = onFinished;
  const clashes = battle.clashes;
  const clash: BattleClash | null = clashes[clashIndex] ?? null;
  const pace = reduceMotion ? 220 : Math.round(900 / speed);

  const hp = useMemo(() => {
    const next = {
      p1: startHp(battle.fighters.p1 ?? []),
      p2: startHp(battle.fighters.p2 ?? []),
    };
    const applied = step === "enter" ? clashIndex : clashIndex + 1;
    for (let index = 0; index < applied && index < clashes.length; index += 1) {
      const row = clashes[index];
      next.p1[row.p1HeroId] = row.p1Hp;
      next.p2[row.p2HeroId] = row.p2Hp;
    }
    return next;
  }, [battle.fighters.p1, battle.fighters.p2, clashIndex, clashes, step]);

  const active = {
    p1: clash?.p1HeroId ?? battle.fighters.p1?.find((fighter) => !fighter.fallen)?.heroId ?? battle.fighters.p1?.[0]?.heroId ?? null,
    p2: clash?.p2HeroId ?? battle.fighters.p2?.find((fighter) => !fighter.fallen)?.heroId ?? battle.fighters.p2?.[0]?.heroId ?? null,
  };

  useEffect(() => {
    if (step === "done") {
      if (finishedRef.current) return;
      finishedRef.current = true;
      onFinishedRef.current();
      return;
    }
    if (!clash) {
      setStep("done");
      return;
    }
    const timer = window.setTimeout(() => {
      if (step === "enter") setStep("strike");
      else if (step === "strike") setStep("settle");
      else if (clashIndex + 1 >= clashes.length) setStep("done");
      else {
        setClashIndex((value) => value + 1);
        setStep("enter");
      }
    }, step === "strike" ? Math.round(pace * 0.7) : pace);
    return () => window.clearTimeout(timer);
  }, [clash, clashIndex, clashes.length, pace, step]);

  function skip() {
    setClashIndex(Math.max(0, clashes.length - 1));
    setStep("done");
  }

  const fallen = {
    p1: (battle.fighters.p1 ?? []).filter((fighter) => (hp.p1[fighter.heroId] ?? fighter.maxHp) <= 0),
    p2: (battle.fighters.p2 ?? []).filter((fighter) => (hp.p2[fighter.heroId] ?? fighter.maxHp) <= 0),
  };

  return (
    <main className="page-shell battle-shell">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Battle arena</p>
          <h1 className="display mt-2 text-5xl text-white md:text-7xl">Five heroes. One hall.</h1>
          <p className="mt-2 max-w-2xl text-[#d8cbb6]">
            Health is power. Heroes clash in the order they were claimed. A fighter at 0 falls, and the next remaining hero walks in.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setSpeed(1)} className={`rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em] ${speed === 1 ? "btn-primary" : "btn-ghost"}`}>
            1x
          </button>
          <button type="button" onClick={() => setSpeed(2)} className={`rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em] ${speed === 2 ? "btn-primary" : "btn-ghost"}`}>
            2x
          </button>
          <button type="button" onClick={skip} className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
            Skip fight
          </button>
        </div>
      </div>

      <section className="battle-arena mt-6">
        <FighterSide
          player={p1}
          accent="#f0c14b"
          fighter={(battle.fighters.p1 ?? []).find((row) => row.heroId === active.p1) ?? null}
          hero={heroOf(p1, active.p1)}
          hp={active.p1 ? hp.p1[active.p1] ?? 0 : 0}
          hitting={step === "strike"}
          fallen={Boolean(clash && step !== "enter" && clash.p1Ko && clash.p1HeroId === active.p1)}
          damage={step !== "enter" && clash ? clash.p2Damage : 0}
          bench={(battle.fighters.p1 ?? []).filter((row) => row.heroId !== active.p1)}
          hpMap={hp.p1}
        />

        <div className="battle-center">
          <p className="text-xs uppercase tracking-[0.28em] text-[#b7aa96]">
            Clash {Math.min(clashIndex + 1, clashes.length)} / {clashes.length}
          </p>
          <AnimatePresence mode="wait">
            {step === "done" ? (
              <motion.p key="done" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="display mt-3 text-4xl text-[#f0c14b]">
                {battle.draw ? "The hall calls a draw" : `${battle.winner === "p1" ? p1.name : p2.name} wins the battle`}
              </motion.p>
            ) : (
              <motion.div key={`${clashIndex}-${step}`} initial={{ opacity: 0, scale: 0.92 }} animate={{ opacity: 1, scale: 1 }} className="text-center">
                <p className="display mt-3 text-4xl text-white">
                  {step === "enter" ? "Heroes take the floor" : step === "strike" ? "Simultaneous strike" : clash?.p1Ko || clash?.p2Ko ? "A hero falls" : "Health drains"}
                </p>
                {clash && step !== "enter" ? (
                  <p className="mt-3 text-[#d8cbb6]">
                    {clash.p1Name} hits for {clash.p1Damage}. {clash.p2Name} hits for {clash.p2Damage}.
                  </p>
                ) : null}
              </motion.div>
            )}
          </AnimatePresence>
          <p className="mt-4 text-sm text-[#b7aa96]">
            Standing: {p1.name} {5 - fallen.p1.length} · {p2.name} {5 - fallen.p2.length}
          </p>
        </div>

        <FighterSide
          player={p2}
          accent="#ff6b63"
          fighter={(battle.fighters.p2 ?? []).find((row) => row.heroId === active.p2) ?? null}
          hero={heroOf(p2, active.p2)}
          hp={active.p2 ? hp.p2[active.p2] ?? 0 : 0}
          hitting={step === "strike"}
          fallen={Boolean(clash && step !== "enter" && clash.p2Ko && clash.p2HeroId === active.p2)}
          damage={step !== "enter" && clash ? clash.p1Damage : 0}
          bench={(battle.fighters.p2 ?? []).filter((row) => row.heroId !== active.p2)}
          hpMap={hp.p2}
        />
      </section>
    </main>
  );
}

function FighterSide({
  player,
  accent,
  fighter,
  hero,
  hp,
  hitting,
  fallen,
  damage,
  bench,
  hpMap,
}: {
  player: PublicPlayer;
  accent: string;
  fighter: BattleFighter | null;
  hero: Character | null;
  hp: number;
  hitting: boolean;
  fallen: boolean;
  damage: number;
  bench: BattleFighter[];
  hpMap: Record<string, number>;
}) {
  const maxHp = fighter?.maxHp ?? 1;
  const width = Math.max(0, Math.min(100, (hp / maxHp) * 100));
  return (
    <section className={`battle-side ${hitting ? "is-hit" : ""} ${fallen ? "is-fallen" : ""}`}>
      <p className="text-xs uppercase tracking-[0.22em] text-[#b7aa96]">{player.id === "p1" ? "Champion One" : "Champion Two"}</p>
      <h2 className="display text-3xl" style={{ color: accent }}>
        {player.name}
      </h2>
      <div className="mt-3">
        <div className="flex items-end justify-between gap-3">
          <p className="display text-2xl text-white">{fighter?.name ?? "Fallen"}</p>
          <p className="display text-3xl text-[#f0c14b]">
            {Math.max(0, hp)} / {maxHp}
          </p>
        </div>
        <div className="hp-track mt-2">
          <div className="hp-fill" style={{ width: `${width}%`, background: accent }} />
        </div>
        {hitting && damage ? <p className="mt-2 text-sm text-[#ff7a73]">Took {damage} damage</p> : null}
        {fallen ? <p className="mt-2 text-sm uppercase tracking-[0.18em] text-[#ff7a73]">Knocked out</p> : null}
      </div>
      {hero ? (
        <motion.div
          key={hero.id}
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: fallen ? 0.45 : 1, y: fallen ? 18 : 0, rotate: fallen ? (player.id === "p1" ? -8 : 8) : 0 }}
          className="mt-4"
        >
          <MarvelCard hero={hero} variant="mini" owner={player.name} showRating showForm />
        </motion.div>
      ) : (
        <p className="mt-6 text-[#b7aa96]">No fighter left.</p>
      )}
      <div className="mt-5 flex flex-wrap gap-2">
        {bench.map((row) => {
          const remaining = hpMap[row.heroId] ?? row.maxHp;
          const down = remaining <= 0;
          return (
            <span key={row.heroId} className={`battle-bench ${down ? "is-down" : ""}`}>
              {row.name}
              <strong>{down ? "out" : remaining}</strong>
            </span>
          );
        })}
      </div>
    </section>
  );
}
