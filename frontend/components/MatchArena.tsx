"use client";

import { AnimatePresence, LayoutGroup, motion, useReducedMotion } from "framer-motion";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { MarvelCard } from "@/components/MarvelCard";
import { autofill, getMatch, placeBid, resolveChoice } from "@/lib/api";
import type { DraftedHero, MatchState, PlayerId, PublicPlayer } from "@/lib/types";

type Stage = "slam" | "bid" | "handoff" | "choice" | "autofill" | "claim" | "reveal";

function playerById(match: MatchState, id: PlayerId) {
  return match.players.find((player) => player.id === id)!;
}

function TeamMat({
  player,
  accent,
  claiming,
  teamCap,
}: {
  player: PublicPlayer;
  accent: string;
  claiming: boolean;
  teamCap: number;
}) {
  const cards = player.team;
  const full = player.team.length >= teamCap;

  return (
    <section className={`player-mat ${claiming ? "is-claiming" : ""}`}>
      <div className="flex items-end justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-[0.22em] text-[#b7aa96]">
            {player.id === "p1" ? "Champion One" : "Champion Two"}
          </p>
          <h2 className="display text-3xl md:text-4xl" style={{ color: accent }}>
            {player.name}
          </h2>
        </div>
        <div className="text-right">
          <div className="display text-3xl text-[#f0c14b]">${player.cash}</div>
          <div className="text-xs uppercase tracking-[0.18em] text-[#b7aa96]">
            {player.team.length} / {teamCap} heroes{full ? " · full" : ""}
          </div>
        </div>
      </div>
      <div className="mt-4 flex min-h-[150px] flex-wrap content-start gap-2">
        {cards.length === 0 ? (
          <p className="text-sm text-[#b7aa96]">Mat is empty. Win a slam card.</p>
        ) : (
          cards.map((slot) => <OwnedCard key={slot.character.id} slot={slot} owner={player.name} />)
        )}
      </div>
    </section>
  );
}

function OwnedCard({ slot, owner }: { slot: DraftedHero; owner: string }) {
  return (
    <motion.div layoutId={`hero-card-${slot.character.id}`} transition={{ type: "spring", stiffness: 260, damping: 24 }}>
      <MarvelCard hero={slot.character} variant="mini" owner={owner} paid={slot.paid} />
    </motion.div>
  );
}

export function MatchArena({ matchId }: { matchId: string }) {
  const router = useRouter();
  const reduceMotion = useReducedMotion();
  const [match, setMatch] = useState<MatchState | null>(null);
  const [error, setError] = useState("");
  const [stage, setStage] = useState<Stage>("slam");
  const [active, setActive] = useState<PlayerId>("p1");
  const [amount, setAmount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [flash, setFlash] = useState(false);
  const matchRef = useRef<MatchState | null>(null);
  const autofillLock = useRef(false);
  matchRef.current = match;

  const featured =
    stage === "claim" || stage === "reveal"
      ? (match?.lastRound?.hero ?? match?.currentHero ?? null)
      : (match?.currentHero ?? match?.lastRound?.hero ?? null);
  const activePlayer = match ? playerById(match, active) : null;
  const claimWinner = match?.lastRound?.winner ?? match?.lastRound?.assignedTo ?? null;

  async function refresh() {
    const next = await getMatch(matchId);
    setMatch(next);
    if (next.phase === "complete") {
      router.replace(`/match/${matchId}/result`);
      return next;
    }
    if (next.phase === "awaiting_choice") {
      setStage("choice");
      return next;
    }
    const p1Locked = next.players.find((player) => player.id === "p1")?.locked;
    const p2Locked = next.players.find((player) => player.id === "p2")?.locked;
    if (p1Locked && !p2Locked) {
      setActive("p2");
      setStage("handoff");
    } else {
      setActive("p1");
      setStage("slam");
    }
    return next;
  }

  useEffect(() => {
    refresh().catch((err) => setError(err instanceof Error ? err.message : "Match failed to load"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchId]);

  useEffect(() => {
    if (stage !== "slam") return;
    setFlash(true);
    const slamMs = reduceMotion ? 280 : 1250;
    const flashMs = reduceMotion ? 120 : 520;
    const slamTimer = window.setTimeout(() => {
      if (matchRef.current?.phase === "auto_fill") {
        void runAutofill();
      } else {
        setStage("bid");
      }
    }, slamMs);
    const flashTimer = window.setTimeout(() => setFlash(false), flashMs);
    return () => {
      window.clearTimeout(slamTimer);
      window.clearTimeout(flashTimer);
    };
  }, [stage, featured?.id, reduceMotion]);

  useEffect(() => {
    if (!activePlayer) return;
    setAmount(Math.min(10, activePlayer.cash));
  }, [active, activePlayer?.cash]);

  const revealText = useMemo(() => {
    if (!match?.lastRound) return "";
    const round = match.lastRound;
    const p1 = playerById(match, "p1");
    const p2 = playerById(match, "p2");
    if (round.method === "both_pass") {
      const toss = round.tossWinner ? playerById(match, round.tossWinner).name : "A champion";
      return `Both passed. Coin toss goes to ${toss}.`;
    }
    const winner = round.winner ? playerById(match, round.winner).name : "Nobody";
    if (round.method === "tie_toss") {
      return `Tied at $${round.paid}. ${winner} wins the toss and pays.`;
    }
    if (round.method === "toss_take") {
      return `${winner} takes ${round.hero.name} for free.`;
    }
    if (round.method === "toss_assign") {
      return `${round.hero.name} is assigned to ${winner}.`;
    }
    if (round.method === "roster_full") {
      return `A roster is already full. ${round.hero.name} goes to ${winner}.`;
    }
    return `${p1.name} bid $${round.bids.p1}. ${p2.name} bid $${round.bids.p2}. ${winner} wins for $${round.paid}.`;
  }, [match]);

  async function afterRound(next: MatchState) {
    setMatch(next);
    if (next.phase === "awaiting_choice") {
      setStage("choice");
      return;
    }
    setStage("claim");
    const wait = reduceMotion ? 240 : 1150;
    window.setTimeout(() => {
      if (next.phase === "complete") {
        router.replace(`/match/${next.id}/result`);
      } else {
        setStage("reveal");
      }
    }, wait);
  }

  async function lockBid(bidAmount: number) {
    if (!match) return;
    setBusy(true);
    setError("");
    try {
      const next = await placeBid(match.id, active, bidAmount);
      if (active === "p1" && next.phase === "bidding") {
        setMatch(next);
        setStage("handoff");
        setActive("p2");
      } else {
        await afterRound(next);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bid failed");
    } finally {
      setBusy(false);
    }
  }

  async function choose(action: "take" | "assign") {
    if (!match?.tossWinner) return;
    setBusy(true);
    setError("");
    try {
      const next = await resolveChoice(match.id, match.tossWinner, action);
      await afterRound(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Choice failed");
    } finally {
      setBusy(false);
    }
  }

  async function runAutofill() {
    const current = matchRef.current;
    if (!current || current.phase !== "auto_fill" || autofillLock.current) return;
    autofillLock.current = true;
    setBusy(true);
    setError("");
    setStage("autofill");
    try {
      const next = await autofill(current.id);
      await afterRound(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Automatic assignment failed");
      setStage("slam");
    } finally {
      autofillLock.current = false;
      setBusy(false);
    }
  }

  function continueDraft() {
    setActive("p1");
    setStage("slam");
  }

  useEffect(() => {
    if (stage !== "reveal" || match?.lastRound?.method !== "roster_full") return;
    const wait = reduceMotion ? 420 : 1400;
    const timer = window.setTimeout(() => continueDraft(), wait);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage, match?.lastRound?.hero.id, match?.lastRound?.method, reduceMotion]);

  if (error && !match) {
    return (
      <main className="mx-auto max-w-xl px-5 py-16">
        <p className="text-[#ff7a73]">{error}</p>
        <Link href="/play" className="mt-4 inline-block text-[#f0c14b]">
          Start a new draft
        </Link>
      </main>
    );
  }

  if (!match) {
    return <main className="grid flex-1 place-items-center text-[#f0c14b]">Lighting the arena...</main>;
  }

  if ((match.phase === "complete" && stage !== "claim") || !featured) {
    return <main className="grid flex-1 place-items-center text-[#f0c14b]">Reading the verdict...</main>;
  }

  const p1 = playerById(match, "p1");
  const p2 = playerById(match, "p2");
  const tossName = match.tossWinner ? playerById(match, match.tossWinner).name : "";
  const showCenterCard =
    stage === "slam" || stage === "bid" || stage === "handoff" || stage === "choice" || stage === "autofill";
  const ownerName = claimWinner ? playerById(match, claimWinner).name : undefined;

  return (
    <LayoutGroup>
      <motion.main
        className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-4 px-4 py-5 md:px-6"
        animate={
          stage === "slam" && !reduceMotion
            ? { x: [0, -7, 6, -3, 0], y: [0, 3, -2, 0] }
            : { x: 0, y: 0 }
        }
        transition={{ duration: 0.42, delay: 0.18 }}
      >
        <div className="flex items-center justify-between gap-3">
          <Link href="/" className="text-xs uppercase tracking-[0.24em] text-[#f0c14b]">
            Power Auction
          </Link>
          <div className="display text-2xl text-white">
            Round {Math.min(match.roundIndex + (stage === "claim" || stage === "reveal" ? 0 : 1), match.packSize)} / {match.packSize}
          </div>
        </div>

        <section className="arena-table p-3 md:p-5">
          {flash ? <div className="slam-flash" /> : null}
          <div className="grid gap-4 md:grid-cols-[minmax(200px,0.85fr)_minmax(280px,1.2fr)_minmax(200px,0.85fr)]">
            <TeamMat
              player={p1}
              accent="#f0c14b"
              claiming={stage === "claim" && claimWinner === "p1"}
              teamCap={match.teamCap ?? 5}
            />

            <div className="flex flex-col items-center">
              <div className="relative flex min-h-[360px] w-full items-center justify-center py-2">
                <AnimatePresence mode="wait">
                  {showCenterCard ? (
                    <motion.div
                      key={featured.id}
                      layoutId={`hero-card-${featured.id}`}
                      initial={
                        reduceMotion
                          ? { opacity: 0 }
                          : { opacity: 0, y: -180, rotate: -16, scale: 1.18 }
                      }
                      animate={
                        reduceMotion
                          ? { opacity: 1 }
                          : { opacity: 1, y: 0, rotate: 0, scale: 1 }
                      }
                      exit={reduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.92 }}
                      transition={
                        reduceMotion
                          ? { duration: 0.2 }
                          : { type: "spring", stiffness: 280, damping: 18, mass: 0.9 }
                      }
                    >
                      <MarvelCard
                        hero={featured}
                        priority
                        animatePower={stage === "slam" || stage === "bid"}
                      />
                    </motion.div>
                  ) : (
                    <motion.p
                      key="claiming"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="display text-4xl text-[#f0c14b]"
                    >
                      {ownerName} claims the card
                    </motion.p>
                  )}
                </AnimatePresence>
              </div>

              <div className="mb-4 flex w-full items-center justify-center gap-6 text-center">
                <div>
                  <p className="text-[10px] uppercase tracking-[0.22em] text-[#b7aa96]">Champion One</p>
                  <p className="display text-2xl text-[#f0c14b]">{p1.name}</p>
                </div>
                <div className="h-8 w-px bg-[#f0c14b]/30" />
                <div>
                  <p className="text-[10px] uppercase tracking-[0.22em] text-[#b7aa96]">Champion Two</p>
                  <p className="display text-2xl text-[#ff6b63]">{p2.name}</p>
                </div>
              </div>

              <div className="panel w-full rounded-3xl p-4 md:p-5">
                <AnimatePresence mode="wait">
                  {stage === "slam" ? (
                    <motion.p
                      key="slam-copy"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="display text-center text-3xl text-white"
                    >
                      {match.phase === "auto_fill"
                        ? "Roster full. This card goes to the rival."
                        : "Card slam. Study the power."}
                    </motion.p>
                  ) : null}

                  {stage === "bid" && activePlayer ? (
                    <motion.div key="bid" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                      <p className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Secret bid</p>
                      <h2 className="display text-3xl text-white md:text-4xl">{activePlayer.name}, lock your number</h2>
                      <p className="mt-1 text-sm text-[#b7aa96]">Purse ${activePlayer.cash}. Zero is a pass.</p>
                      <input
                        type="range"
                        min={0}
                        max={activePlayer.cash}
                        value={amount}
                        onChange={(event) => setAmount(Number(event.target.value))}
                        className="mt-4 w-full accent-[#e10600]"
                      />
                      <div className="display mt-2 text-5xl text-[#f0c14b]">${amount}</div>
                      <div className="mt-4 flex flex-wrap gap-3">
                        <button
                          disabled={busy}
                          onClick={() => lockBid(amount)}
                          className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]"
                        >
                          Lock ${amount}
                        </button>
                        <button
                          disabled={busy}
                          onClick={() => lockBid(0)}
                          className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]"
                        >
                          Pass
                        </button>
                      </div>
                    </motion.div>
                  ) : null}

                  {stage === "handoff" ? (
                    <motion.div key="handoff" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="display text-4xl text-white">Pass the device</p>
                      <p className="mt-2 text-[#d8cbb6]">{p2.name}, the next secret bid is yours. No peeking at the first number.</p>
                      <button onClick={() => setStage("bid")} className="btn-primary mt-5 rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                        I am {p2.name}
                      </button>
                    </motion.div>
                  ) : null}

                  {stage === "choice" ? (
                    <motion.div key="choice" initial={{ opacity: 0, rotateY: 70 }} animate={{ opacity: 1, rotateY: 0 }} className="text-center">
                      <div className="coin mx-auto">M</div>
                      <p className="display mt-4 text-4xl text-white">Coin toss: {tossName}</p>
                      <p className="mt-2 text-[#d8cbb6]">
                        Both champions passed. {tossName} may take {featured.name} for free, or assign them to the rival.
                      </p>
                      <div className="mt-5 flex flex-wrap justify-center gap-3">
                        <button disabled={busy} onClick={() => choose("take")} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                          Take for $0
                        </button>
                        <button disabled={busy} onClick={() => choose("assign")} className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                          Assign to rival
                        </button>
                      </div>
                    </motion.div>
                  ) : null}

                  {stage === "autofill" ? (
                    <motion.p
                      key="autofill-copy"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="display text-center text-3xl text-white"
                    >
                      Five heroes locked. Assigning the rest.
                    </motion.p>
                  ) : null}

                  {stage === "claim" ? (
                    <motion.div key="claim" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Card in flight</p>
                      <p className="display mt-2 text-3xl text-white">{revealText}</p>
                    </motion.div>
                  ) : null}

                  {stage === "reveal" ? (
                    <motion.div key="reveal" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                      <p className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Round result</p>
                      <p className="display mt-2 text-3xl text-white md:text-4xl">{revealText}</p>
                      <button onClick={continueDraft} className="btn-primary mt-5 rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                        Next hero
                      </button>
                    </motion.div>
                  ) : null}
                </AnimatePresence>
                {error ? <p className="mt-3 text-[#ff7a73]">{error}</p> : null}
              </div>
            </div>

            <TeamMat
              player={p2}
              accent="#ff6b63"
              claiming={stage === "claim" && claimWinner === "p2"}
              teamCap={match.teamCap ?? 5}
            />
          </div>
        </section>
      </motion.main>
    </LayoutGroup>
  );
}
