"use client";

import { AnimatePresence, LayoutGroup, motion, useReducedMotion } from "framer-motion";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { BattleArena } from "@/components/BattleArena";
import { CoinFlip } from "@/components/CoinFlip";
import { MarvelCard } from "@/components/MarvelCard";
import { ShareRoom } from "@/components/ShareRoom";
import { StatusScreen } from "@/components/StatusPanel";
import {
  battleSeenKey,
  continueRound,
  decideToss,
  fillRemaining,
  finishBattle,
  getRoom,
  leaveRoom,
  placeBid,
  readSeat,
  resolveChoice,
  seatRival,
  startRoom,
} from "@/lib/api";
import { ratingsHideKey } from "@/lib/ghost";
import type { DraftedHero, MatchState, PlayerId, PublicPlayer, RoomState } from "@/lib/types";

type Stage = "slam" | "ready" | "bid" | "handoff" | "wait" | "toss_call" | "toss" | "choice" | "fill" | "claim" | "reveal";

function playerById(match: MatchState, id: PlayerId) {
  return match.players.find((player) => player.id === id)!;
}

function subscribeSeat() {
  return () => undefined;
}

function useSeatToken(roomCode: string) {
  return useSyncExternalStore(
    subscribeSeat,
    () => readSeat(roomCode),
    () => null,
  );
}

function useIsClient() {
  return useSyncExternalStore(
    subscribeSeat,
    () => true,
    () => false,
  );
}

function TeamMat({
  player,
  accent,
  claiming,
  teamCap,
  showRating,
  showForm,
}: {
  player: PublicPlayer;
  accent: string;
  claiming: boolean;
  teamCap: number;
  showRating: boolean;
  showForm: boolean;
}) {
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
            {player.team.length} / {teamCap} heroes
            {player.locked ? " · locked" : ""}
          </div>
        </div>
      </div>
      <div className="mt-4 flex min-h-[150px] flex-wrap content-start gap-2">
        {player.team.length === 0 ? (
          <p className="text-sm text-[#b7aa96]">Mat is empty. Win a slam card.</p>
        ) : (
          player.team.map((slot) => (
            <OwnedCard key={slot.character.id} slot={slot} owner={player.name} showRating={showRating} showForm={showForm} />
          ))
        )}
      </div>
    </section>
  );
}

function OwnedCard({
  slot,
  owner,
  showRating,
  showForm,
}: {
  slot: DraftedHero;
  owner: string;
  showRating: boolean;
  showForm: boolean;
}) {
  return (
    <motion.div layoutId={`hero-card-${slot.character.id}`} transition={{ type: "spring", stiffness: 260, damping: 24 }}>
      <MarvelCard hero={slot.character} variant="mini" owner={owner} paid={slot.paid} showRating={showRating} showForm={showForm} />
    </motion.div>
  );
}

export function MatchArena({ roomCode }: { roomCode: string }) {
  const router = useRouter();
  const reduceMotion = useReducedMotion();
  const token = useSeatToken(roomCode);
  const isClient = useIsClient();
  const [room, setRoom] = useState<RoomState | null>(null);
  const [error, setError] = useState("");
  const [stage, setStage] = useState<Stage>("slam");
  const [active, setActive] = useState<PlayerId>("p1");
  const [amount, setAmount] = useState(10);
  const [busy, setBusy] = useState(false);
  const [roundKey, setRoundKey] = useState("");
  const [ratingsHidden, setRatingsHidden] = useState(false);
  const [battleSeen, setBattleSeen] = useState(false);
  const [rivalName, setRivalName] = useState("Challenger");
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const stageRef = useRef(stage);
  const advancingRef = useRef(false);
  const assignRef = useRef<() => Promise<void>>(async () => undefined);
  const nextRef = useRef<() => Promise<void>>(async () => undefined);

  const match = room?.match ?? null;
  const featured =
    stage === "claim" || stage === "reveal"
      ? (match?.lastRound?.hero ?? match?.currentHero ?? null)
      : (match?.currentHero ?? match?.lastRound?.hero ?? null);
  const claimWinner = match?.lastRound?.winner ?? match?.lastRound?.assignedTo ?? null;
  const viewer = room?.viewer;
  const spectator = viewer?.role === "spectator" || !viewer?.role;
  const matchRef = useRef(match);
  const roomRef = useRef(room);
  const viewerIdRef = useRef(viewer?.playerId);
  const localHost = room?.mode === "local" && viewer?.isHost;
  const matchKey = match
    ? `${match.phase}:${match.currentHero?.id ?? ""}:${match.lastRound?.hero.id ?? ""}:${match.roundIndex}`
    : "";

  if (match && matchKey !== roundKey) {
    setRoundKey(matchKey);
    if (match.phase === "reveal") {
      setStage(match.lastRound?.method === "tie_toss" ? "toss" : "claim");
    } else if (match.phase === "complete") {
      setStage("reveal");
    } else {
      setActive(room?.mode !== "local" && viewer?.playerId ? viewer.playerId : "p1");
      setStage("slam");
    }
  }

  useEffect(() => {
    if (!isClient || token) return;
    router.replace(`/join?code=${roomCode}`);
  }, [isClient, token, roomCode, router]);

  useEffect(() => {
    if (!isClient) return;
    setRatingsHidden(sessionStorage.getItem(ratingsHideKey(roomCode)) === "1");
    setBattleSeen(sessionStorage.getItem(battleSeenKey(roomCode)) === "1");
  }, [isClient, roomCode]);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;

    async function pull() {
      try {
        const next = await getRoom(roomCode, token);
        if (cancelled) return;
        setRoom(next);
        const watchingBattle = Boolean(next.match?.battle) && sessionStorage.getItem(battleSeenKey(roomCode)) !== "1";
        setSecondsLeft(next.match?.bidSecondsLeft ?? null);
        if (
          next.status === "complete" &&
          !watchingBattle &&
          (Boolean(next.match?.forfeitWinner) ||
            (stageRef.current !== "claim" && stageRef.current !== "reveal" && stageRef.current !== "toss"))
        ) {
          router.replace(`/room/${roomCode}/result`);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Room failed to load");
      }
    }

    void pull();
    const timer = window.setInterval(() => {
      void pull();
    }, 1000);
    const onGhost = () => {
      void pull();
    };
    window.addEventListener("mav-ghost", onGhost);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
      window.removeEventListener("mav-ghost", onGhost);
    };
  }, [token, roomCode, router]);

  useEffect(() => {
    if (secondsLeft === null) return;
    const timer = window.setInterval(() => {
      setSecondsLeft((value) => (value === null ? null : Math.max(0, value - 1)));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [secondsLeft === null, match?.roundIndex, match?.phase]);

  useEffect(() => {
    if (stage !== "slam") return;
    const slamMs = reduceMotion ? 280 : 1250;
    const slamTimer = window.setTimeout(() => setStage("ready"), slamMs);
    return () => window.clearTimeout(slamTimer);
  }, [stage, featured?.id, reduceMotion]);

  useEffect(() => {
    if (stage !== "claim") return;
    const wait = reduceMotion ? 240 : 1150;
    const timer = window.setTimeout(() => setStage("reveal"), wait);
    return () => window.clearTimeout(timer);
  }, [stage, reduceMotion]);

  useEffect(() => {
    if (stage !== "ready" || spectator) return;
    const timer = window.setTimeout(() => {
      const current = matchRef.current;
      if (!current) return;
      if (current.phase === "awaiting_toss") {
        setStage("toss_call");
        return;
      }
      if (current.phase === "awaiting_choice") {
        setStage("toss");
        return;
      }
      if (current.phase === "roster_fill") {
        setStage("fill");
        return;
      }
      const liveMatch = matchRef.current;
      const liveRoom = roomRef.current;
      if (!liveMatch || liveMatch.phase !== "bidding" || !liveRoom) return;
      if (liveRoom.mode === "online" || liveRoom.mode === "computer") {
        const seat = viewerIdRef.current;
        const mine = seat ? playerById(liveMatch, seat) : null;
        setActive(seat ?? "p1");
        setAmount(Math.min(10, mine?.cash ?? 10));
        setStage(mine?.locked ? "wait" : "bid");
        return;
      }
      if (liveMatch.bidTurn) setActive(liveMatch.bidTurn);
      else setActive("p1");
      setAmount(Math.min(10, playerById(liveMatch, "p1").cash));
      setStage("bid");
    }, reduceMotion ? 180 : 650);
    return () => window.clearTimeout(timer);
  }, [stage, match?.phase, match?.roundIndex, room?.mode, spectator, viewer?.playerId, reduceMotion]);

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
    if (round.method === "tie_toss") return `Tied at $${round.paid}. ${winner} wins the toss and pays.`;
    if (round.method === "toss_take") return `${winner} takes ${round.hero.name} for free.`;
    if (round.method === "toss_assign") return `${round.hero.name} is assigned to ${winner}.`;
    if (round.method === "roster_full") return `A roster is already full. ${round.hero.name} goes to ${winner}.`;
    return `${p1.name} bid $${round.bids.p1}. ${p2.name} bid $${round.bids.p2}. ${winner} wins for $${round.paid}.`;
  }, [match]);

  async function lockBid(bidAmount: number) {
    if (!match || !token) return;
    setBusy(true);
    setError("");
    try {
      const next = await placeBid(roomCode, token, bidAmount, room?.mode === "local" ? active : undefined);
      setRoom(next);
      if (room?.mode === "local" && (next.match?.bidTurn === "p2" || active === "p1") && next.match?.phase === "bidding") {
        setStage("handoff");
        setActive("p2");
      } else if (next.match?.phase === "bidding") {
        setStage("wait");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bid failed");
    } finally {
      setBusy(false);
    }
  }

  async function callToss(winner: PlayerId) {
    if (!match || !token) return;
    setBusy(true);
    setError("");
    try {
      const next = await decideToss(
        roomCode,
        token,
        winner,
        room?.mode === "local" ? match.ghostCaller ?? viewer?.playerId ?? undefined : undefined,
      );
      setRoom(next);
      if (next.match?.phase === "awaiting_choice" || next.match?.lastRound?.method === "tie_toss") {
        setStage("toss");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not call the toss");
    } finally {
      setBusy(false);
    }
  }

  async function choose(action: "take" | "assign") {
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      setRoom(await resolveChoice(roomCode, token, action));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Choice failed");
    } finally {
      setBusy(false);
    }
  }

  async function refreshRoom() {
    if (!token) return null;
    const next = await getRoom(roomCode, token);
    setRoom(next);
    return next;
  }

  async function assignCard() {
    if (!token || advancingRef.current) return;
    advancingRef.current = true;
    setBusy(true);
    setError("");
    try {
      setRoom(await fillRemaining(roomCode, token));
    } catch (err) {
      try {
        const next = await refreshRoom();
        if (next?.match?.phase === "roster_fill") {
          setError(err instanceof Error ? err.message : "Assignment failed");
        }
      } catch {
        setError(err instanceof Error ? err.message : "Assignment failed");
      }
    } finally {
      advancingRef.current = false;
      setBusy(false);
    }
  }

  async function nextHero() {
    if (!token || advancingRef.current) return;
    advancingRef.current = true;
    setBusy(true);
    setError("");
    try {
      const next = await continueRound(roomCode, token);
      setRoom(next);
      if (next.status === "complete" && (next.match?.forfeitWinner || sessionStorage.getItem(battleSeenKey(roomCode)) === "1")) {
        router.replace(`/room/${roomCode}/result`);
      }
    } catch (err) {
      try {
        const next = await refreshRoom();
        if (next?.status === "complete" && sessionStorage.getItem(battleSeenKey(roomCode)) === "1") {
          router.replace(`/room/${roomCode}/result`);
        } else if (next?.match?.phase === "reveal") {
          setError(err instanceof Error ? err.message : "Could not open the next card");
        }
      } catch {
        setError(err instanceof Error ? err.message : "Could not open the next card");
      }
    } finally {
      advancingRef.current = false;
      setBusy(false);
    }
  }

  useEffect(() => {
    stageRef.current = stage;
    matchRef.current = match;
    roomRef.current = room;
    viewerIdRef.current = viewer?.playerId;
    assignRef.current = assignCard;
    nextRef.current = nextHero;
  });

  useEffect(() => {
    if (stage !== "fill" || spectator) return;
    const timer = window.setTimeout(() => {
      void assignRef.current();
    }, reduceMotion ? 500 : 1500);
    return () => window.clearTimeout(timer);
  }, [stage, featured?.id, spectator, reduceMotion]);

  useEffect(() => {
    if (stage !== "reveal" || spectator) return;
    const timer = window.setTimeout(() => {
      void nextRef.current();
    }, reduceMotion ? 700 : 2200);
    return () => window.clearTimeout(timer);
  }, [stage, match?.roundIndex, match?.lastRound?.hero.id, spectator, reduceMotion]);

  async function leaveMatch() {
    if (!token) return;
    setBusy(true);
    try {
      const next = await leaveRoom(roomCode, token);
      setRoom(next);
      if (next.status === "complete") router.replace(`/room/${roomCode}/result`);
      else router.replace("/play");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not leave the hall");
    } finally {
      setBusy(false);
    }
  }

  async function addRival() {
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      setRoom(await seatRival(roomCode, token, rivalName));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not seat that rival");
    } finally {
      setBusy(false);
    }
  }

  async function beginDraft() {
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      setRoom(await startRoom(roomCode, token));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the draft");
    } finally {
      setBusy(false);
    }
  }

  if (!isClient || !token) {
    return <StatusScreen message="Checking your seat..." />;
  }

  if (error && !room) {
    return (
      <main className="page-shell">
        <section className="panel rounded-3xl p-6">
          <p className="text-[#ff7a73]">{error}</p>
          <Link href="/play" className="btn-ghost mt-4 inline-flex rounded-full px-5 py-2 uppercase tracking-[0.16em]">
            Start a new draft
          </Link>
        </section>
      </main>
    );
  }

  if (!room) {
    return <StatusScreen message="Lighting the arena..." />;
  }

  if (room.status === "lobby" || !match) {
    const rivalReady = room.players.find((seat) => seat.playerId === "p2")?.filled;
    return (
      <main className="page-shell gap-5">
        <Link href="/" className="text-sm uppercase tracking-[0.24em] text-[#f0c14b]">
          Back to hall
        </Link>
        <h1 className="display text-6xl text-white">Room lobby</h1>
        <ShareRoom code={room.code} autoCopy={Boolean(viewer?.isHost)} />
        <section className="panel rounded-3xl p-6">
          <p className="text-xs uppercase tracking-[0.22em] text-[#b7aa96]">Champions</p>
          <ul className="mt-3 space-y-2 text-lg text-white">
            {room.players.map((seat) => (
              <li key={seat.playerId}>
                {seat.playerId === "p1" ? "One" : "Two"}: {seat.filled ? seat.name : "Waiting for a challenger"}
              </li>
            ))}
          </ul>
          <p className="mt-5 text-xs uppercase tracking-[0.22em] text-[#b7aa96]">
            Spectators {room.spectators.length} / {room.spectatorSlots}
          </p>
          <p className="mt-2 text-[#d8cbb6]">
            {room.spectators.length ? room.spectators.map((seat) => seat.name).join(", ") : "No spectators yet."}
          </p>
          <p className="mt-5 text-sm text-[#d8cbb6]">
            Send the invite link. The room code fills in automatically when the other champion or a spectator opens it.
          </p>
          {viewer?.ghost && viewer.isHost && !rivalReady ? (
            <div className="mt-5 grid gap-3 md:grid-cols-[1fr_auto]">
              <input value={rivalName} onChange={(event) => setRivalName(event.target.value)} maxLength={24} className="field-input" />
              <button type="button" disabled={busy} onClick={() => void addRival()} className="btn-ghost rounded-full px-5 py-3 uppercase tracking-[0.16em]">
                Seat this rival
              </button>
            </div>
          ) : null}
          {viewer?.isHost ? (
            <button
              disabled={busy || !rivalReady}
              onClick={beginDraft}
              className="btn-primary mt-6 w-full rounded-full py-3 uppercase tracking-[0.16em] disabled:opacity-50"
            >
              {rivalReady ? "Start the draft" : "Waiting for champion two"}
            </button>
          ) : (
            <p className="mt-6 text-[#d8cbb6]">Waiting for {room.hostName} to start the draft.</p>
          )}
          {error ? <p className="mt-3 text-[#ff7a73]">{error}</p> : null}
        </section>
        <Link href="/play" className="btn-ghost rounded-full px-6 py-3 text-center uppercase tracking-[0.16em]">
          Create another room
        </Link>
      </main>
    );
  }

  if (match.battle && !battleSeen) {
    return (
      <BattleArena
        match={match}
        onFinished={() => {
          sessionStorage.setItem(battleSeenKey(roomCode), "1");
          setBattleSeen(true);
          if (token) {
            void finishBattle(roomCode, token).catch(() => undefined);
          }
          router.replace(`/room/${roomCode}/result`);
        }}
      />
    );
  }

  if (match.phase === "battle" || match.phase === "complete" || !featured) {
    return <StatusScreen message="Reading the verdict..." />;
  }

  const p1 = playerById(match, "p1");
  const p2 = playerById(match, "p2");
  const tossName = match.tossWinner ? playerById(match, match.tossWinner).name : "";
  const canChoose = Boolean(localHost || viewer?.playerId === match.tossWinner || (room.mode === "computer" && match.tossWinner === "p1"));
  const showCenterCard = stage === "slam" || stage === "ready" || stage === "bid" || stage === "handoff" || stage === "wait" || stage === "toss_call" || stage === "toss" || stage === "choice" || stage === "fill";
  const ghostCaller = match.ghostCaller ? playerById(match, match.ghostCaller) : null;
  const canCallToss = Boolean(
    viewer?.ghostToss && (ghostCaller ? localHost || viewer?.playerId === ghostCaller.id : viewer?.ghost),
  );
  const tossWinnerId = match.tossWinner ?? match.lastRound?.tossWinner ?? null;
  const ownerName = claimWinner ? playerById(match, claimWinner).name : undefined;
  const mySeat = viewer?.playerId ? playerById(match, viewer.playerId) : null;
  const activePlayer = playerById(match, active);
  const ghostPeek = Boolean(match.ratingsRevealed) && Boolean(viewer?.ghostRatings);
  const showRating = Boolean(match.ratingsRevealed) && (!ghostPeek || !ratingsHidden);
  const showForm = Boolean(match.formsRevealed) && (!viewer?.ghostForms || !ratingsHidden);

  function toggleRatings() {
    setRatingsHidden((hidden) => {
      const next = !hidden;
      sessionStorage.setItem(ratingsHideKey(roomCode), next ? "1" : "0");
      return next;
    });
  }

  return (
    <LayoutGroup>
      <motion.main
        className="page-shell arena-shell gap-4"
        animate={stage === "slam" && !reduceMotion ? { x: [0, -7, 6, -3, 0], y: [0, 3, -2, 0] } : { x: 0, y: 0 }}
        transition={{ duration: 0.42, delay: 0.18 }}
      >
        <div className="flex items-center justify-between gap-3">
          <Link href="/" className="text-xs uppercase tracking-[0.24em] text-[#f0c14b]">
            Power Auction
          </Link>
          <div className="flex items-center gap-3">
            {ghostPeek ? (
              <button type="button" onClick={toggleRatings} className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
                {ratingsHidden ? "Show ratings" : "Hide ratings"}
              </button>
            ) : null}
            <div className="text-right">
              <div className="display text-2xl text-white">
                Round {Math.min(match.roundIndex + 1, match.packSize)} / {match.packSize}
              </div>
              {match.phase === "bidding" && secondsLeft !== null ? (
                <div className={`bid-clock ${secondsLeft <= 5 ? "is-hot" : ""}`}>{secondsLeft}s</div>
              ) : null}
            </div>
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <ShareRoom code={room.code} />
          <div className="flex flex-wrap items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#b7aa96]">
            <span className={room.p1Connected === false ? "presence is-off" : "presence"}>{p1.name}</span>
            <span className={room.p2Connected === false ? "presence is-off" : "presence"}>{p2.name}</span>
            {!spectator ? (
              <button type="button" disabled={busy} onClick={() => void leaveMatch()} className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
                Leave
              </button>
            ) : null}
          </div>
        </div>

        <section className="arena-table p-3 md:p-5">
          {stage === "slam" ? <div className="slam-flash" /> : null}
          <div className="arena-grid">
            <TeamMat
              player={p1}
              accent="#f0c14b"
              claiming={stage === "claim" && claimWinner === "p1"}
              teamCap={match.teamCap ?? 5}
              showRating={showRating}
              showForm={showForm}
            />

            <div className="arena-center flex flex-col items-center">
              <div className="relative flex min-h-[360px] w-full items-center justify-center py-2">
                <AnimatePresence mode="wait">
                  {showCenterCard ? (
                    <motion.div
                      key={featured.id}
                      layoutId={`hero-card-${featured.id}`}
                      initial={reduceMotion ? { opacity: 0 } : { opacity: 0, y: -180, rotate: -16, scale: 1.18 }}
                      animate={reduceMotion ? { opacity: 1 } : { opacity: 1, y: 0, rotate: 0, scale: 1 }}
                      exit={reduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.92 }}
                      transition={reduceMotion ? { duration: 0.2 } : { type: "spring", stiffness: 280, damping: 18, mass: 0.9 }}
                    >
                      <MarvelCard hero={featured} priority showRating={showRating} showForm={showForm} />
                    </motion.div>
                  ) : (
                    <motion.p key="claiming" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="display text-4xl text-[#f0c14b]">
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
                    <motion.p key="slam-copy" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="display text-center text-3xl text-white">
                      {showRating ? "Card slam. Ratings are open." : "Card slam. Ratings stay sealed."}
                    </motion.p>
                  ) : null}

                  {stage === "ready" ? (
                    <motion.div key="ready" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="display text-3xl text-white">
                        {showRating ? "Study the card. Ratings are open for you." : "Study the card. Ratings stay hidden until the battle."}
                      </p>
                      <p className="mt-3 text-[#d8cbb6]">
                        {spectator
                          ? "You are watching. The next move opens on its own."
                          : match.phase === "roster_fill"
                            ? "One roster is full. This card goes to the other champion."
                              : match.phase === "awaiting_toss"
                              ? canCallToss
                                ? "Call the toss."
                                : "The hall is flipping the coin."
                              : match.phase === "awaiting_choice"
                                ? "Both champions passed. The initials come up next."
                                : "Bidding opens on its own."}
                      </p>
                    </motion.div>
                  ) : null}

                  {stage === "bid" ? (
                    <motion.div key="bid" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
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
                        <button disabled={busy} onClick={() => lockBid(amount)} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                          Lock ${amount}
                        </button>
                        <button disabled={busy} onClick={() => lockBid(0)} className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                          Pass
                        </button>
                      </div>
                    </motion.div>
                  ) : null}

                  {stage === "handoff" ? (
                    <motion.div key="handoff" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="display text-4xl text-white">Pass the device</p>
                      <p className="mt-2 text-[#d8cbb6]">{p2.name}, the next secret bid is yours. No peeking at the first number.</p>
                      <button
                        onClick={() => {
                          setAmount(Math.min(10, p2.cash));
                          setStage("bid");
                        }}
                        className="btn-primary mt-5 rounded-full px-6 py-3 uppercase tracking-[0.16em]"
                      >
                        I am {p2.name}
                      </button>
                    </motion.div>
                  ) : null}

                  {stage === "wait" ? (
                    <motion.p key="wait" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="display text-center text-3xl text-white">
                      {mySeat?.locked ? "Bid locked. Waiting for the rival." : "Waiting for both champions to lock."}
                    </motion.p>
                  ) : null}

                  {stage === "toss_call" ? (
                    <motion.div key="toss-call" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="text-center">
                      <p className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Toss call</p>
                      <p className="display mt-2 text-3xl text-white md:text-4xl">
                        {canCallToss ? "Call the toss" : "The hall is flipping the coin"}
                      </p>
                      <p className="mt-3 text-[#d8cbb6]">
                        {match.tossReason === "tie_toss"
                          ? "The bids tied. The called winner takes the hero and pays."
                          : "Both champions passed. The called winner then takes or assigns the hero."}
                      </p>
                      {canCallToss ? (
                        <div className="mt-5 flex flex-wrap justify-center gap-3">
                          <button disabled={busy} onClick={() => callToss("p1")} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                            {p1.name} wins the toss
                          </button>
                          <button disabled={busy} onClick={() => callToss("p2")} className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                            {p2.name} wins the toss
                          </button>
                        </div>
                      ) : (
                        <p className="mt-4 text-[#d8cbb6]">The coin is still in the air.</p>
                      )}
                    </motion.div>
                  ) : null}

                  {stage === "toss" && tossWinnerId ? (
                    <motion.div key={`toss-${featured.id}-${tossWinnerId}`} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                      <CoinFlip
                        p1Name={p1.name}
                        p2Name={p2.name}
                        winner={tossWinnerId}
                        reduceMotion={reduceMotion}
                        onSettled={() => {
                          if (match.phase === "reveal") setStage("claim");
                        }}
                      >
                        {(settled) =>
                          !settled ? null : match.phase === "awaiting_choice" ? (
                            <div className="mt-4">
                              <p className="text-[#d8cbb6]">
                                Both champions passed. {tossName} may take {featured.name} for free, or assign them to the rival.
                              </p>
                              {canChoose ? (
                                <div className="mt-5 flex flex-wrap justify-center gap-3">
                                  <button disabled={busy} onClick={() => choose("take")} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                                    Take for $0
                                  </button>
                                  <button disabled={busy} onClick={() => choose("assign")} className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                                    Assign to rival
                                  </button>
                                </div>
                              ) : (
                                <p className="mt-4 text-[#d8cbb6]">Waiting for {tossName} to decide.</p>
                              )}
                            </div>
                          ) : (
                            <p className="mt-4 text-[#d8cbb6]">{revealText}</p>
                          )
                        }
                      </CoinFlip>
                    </motion.div>
                  ) : null}

                  {stage === "fill" ? (
                    <motion.div key="fill" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="display text-3xl text-white">One roster is full.</p>
                      <p className="mt-2 text-[#d8cbb6]">
                        {featured.name} flies to {playerById(match, p1.team.length >= (match.teamCap ?? 5) ? "p2" : "p1").name}.
                      </p>
                    </motion.div>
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
                      <p className="mt-4 text-[#d8cbb6]">
                        {match.roundIndex + 1 >= match.packSize ? "The battle is next." : "The next hero comes up on its own."}
                      </p>
                    </motion.div>
                  ) : null}
                </AnimatePresence>
                {spectator ? (
                  <p className="mt-3 text-xs uppercase tracking-[0.18em] text-[#b7aa96]">Spectator view</p>
                ) : null}
                {error ? <p className="mt-3 text-[#ff7a73]">{error}</p> : null}
              </div>
            </div>

            <TeamMat
              player={p2}
              accent="#ff6b63"
              claiming={stage === "claim" && claimWinner === "p2"}
              teamCap={match.teamCap ?? 5}
              showRating={showRating}
              showForm={showForm}
            />
          </div>
        </section>
      </motion.main>
    </LayoutGroup>
  );
}
