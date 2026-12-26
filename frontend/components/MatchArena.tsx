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
  recapSeenKey,
  walkoutSeenKey,
  decideToss,
  fillRemaining,
  finishBattle,
  getRoom,
  leaveRoom,
  placeBid,
  readSeat,
  resolveChoice,
  seatRival,
  skipHero,
  startRoom,
  takeFree,
} from "@/lib/api";
import { ratingsHideKey } from "@/lib/ghost";
import { pingHall } from "@/lib/notify";
import { slamMotif } from "@/lib/slam";
import { isMuted, playCue, setMuted, unlockAudio } from "@/lib/sound";
import type { DraftedHero, MatchState, PlayerId, PublicPlayer, RoomState } from "@/lib/types";

type Stage = "walkout" | "slam" | "ready" | "bid" | "handoff" | "wait" | "toss_call" | "toss" | "choice" | "fill" | "claim" | "reveal";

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
            {" · "}
            {player.unlimitedSkips ? "∞ skips" : `${player.skips ?? 0} skips`}
            {player.locked ? " · high bid" : ""}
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
  const [bidDraft, setBidDraft] = useState("10");
  const bidDraftFocused = useRef(false);
  const [busy, setBusy] = useState(false);
  const [roundKey, setRoundKey] = useState("");
  const [ratingsHidden, setRatingsHidden] = useState(false);
  const [battleSeen, setBattleSeen] = useState(false);
  const [recapSeen, setRecapSeen] = useState(false);
  const [rivalName, setRivalName] = useState("Challenger");
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [skipFlash, setSkipFlash] = useState<string | null>(null);
  const [muted, setMutedState] = useState(false);
  const lastSkipGained = useRef<string | null>(null);
  const lastHighBid = useRef(0);
  const lastSkipOffer = useRef(false);
  const lastClaimKey = useRef("");
  const stallKey = useRef("");
  const stallPinged = useRef("");
  const [stallNotice, setStallNotice] = useState<string | null>(null);
  const [raiseFlash, setRaiseFlash] = useState<string | null>(null);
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
      const walkoutPending =
        match.roundIndex === 0 &&
        match.phase === "bidding" &&
        typeof window !== "undefined" &&
        sessionStorage.getItem(walkoutSeenKey(roomCode)) !== "1";
      setStage(walkoutPending ? "walkout" : "slam");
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
    setRecapSeen(sessionStorage.getItem(recapSeenKey(roomCode)) === "1");
    setMutedState(isMuted());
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
        const gained = next.match?.skipGained ?? null;
        if (gained && gained !== lastSkipGained.current) {
          const winner = next.match?.players.find((player) => player.id === gained);
          lastSkipGained.current = gained;
          setSkipFlash(`${winner?.name ?? "A champion"} +1 skip`);
        }
        if (!gained) lastSkipGained.current = null;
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
    }, 400);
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
    if (stage !== "walkout") return;
    playCue("walkout");
    const wait = reduceMotion ? 400 : 1800;
    const timer = window.setTimeout(() => {
      sessionStorage.setItem(walkoutSeenKey(roomCode), "1");
      setStage("slam");
    }, wait);
    return () => window.clearTimeout(timer);
  }, [stage, reduceMotion, roomCode]);

  useEffect(() => {
    if (stage !== "slam") return;
    playCue("slam");
    const slamMs = reduceMotion ? 280 : 1250;
    const slamTimer = window.setTimeout(() => setStage("ready"), slamMs);
    return () => window.clearTimeout(slamTimer);
  }, [stage, featured?.id, reduceMotion]);

  useEffect(() => {
    if (!match || match.phase !== "bidding") return;
    if ((match.highBid ?? 0) > lastHighBid.current) {
      playCue("raise");
      if ((secondsLeft ?? 99) <= 2 && match.highBidder) {
        setRaiseFlash(`${playerById(match, match.highBidder).name} raised with ${secondsLeft ?? 0}s left`);
      }
    }
    lastHighBid.current = match.highBid ?? 0;
    if (match.skipOffer && !lastSkipOffer.current) playCue("skip");
    lastSkipOffer.current = Boolean(match.skipOffer);
  }, [match, match?.phase, match?.highBid, match?.highBidder, match?.skipOffer, secondsLeft]);

  useEffect(() => {
    if (!raiseFlash) return;
    const timer = window.setTimeout(() => setRaiseFlash(null), reduceMotion ? 700 : 1600);
    return () => window.clearTimeout(timer);
  }, [raiseFlash, reduceMotion]);

  useEffect(() => {
    if (match?.phase !== "bidding" || secondsLeft === null || secondsLeft > 5 || secondsLeft <= 0) return;
    playCue("tick");
  }, [secondsLeft, match?.phase]);

  useEffect(() => {
    if (!match || spectator) return;
    const seat = viewer?.playerId;
    const localTurn = room?.mode === "local";
    const myTurn =
      localTurn ||
      (match.phase === "bidding" && Boolean(seat) && (match.bidTurn ?? "p1") === seat) ||
      (match.phase === "awaiting_toss" && Boolean(seat) && (match.ghostCaller ?? seat) === seat) ||
      (match.phase === "awaiting_choice" && Boolean(seat) && match.tossWinner === seat) ||
      ((match.phase === "roster_fill" || match.phase === "reveal") && Boolean(seat));
    const key = `${match.phase}:${match.roundIndex}:${match.bidTurn ?? ""}:${match.tossWinner ?? ""}:${match.ghostCaller ?? ""}:${match.currentHero?.id ?? ""}`;
    if (!myTurn) {
      stallKey.current = key;
      setStallNotice(null);
      return;
    }
    if (stallKey.current !== key) {
      stallKey.current = key;
      setStallNotice(null);
    }
    const timer = window.setTimeout(() => {
      if (stallPinged.current === key) return;
      stallPinged.current = key;
      const body = "The draft is waiting on your move.";
      setStallNotice(body);
      pingHall("Your move", body);
    }, 8000);
    return () => window.clearTimeout(timer);
  }, [match?.phase, match?.roundIndex, match?.bidTurn, match?.tossWinner, match?.ghostCaller, match?.currentHero?.id, room?.mode, spectator, viewer?.playerId]);

  useEffect(() => {
    if (stage !== "claim" || !match?.lastRound) return;
    const key = `${match.lastRound.hero.id}:${match.lastRound.paid}`;
    if (lastClaimKey.current === key) return;
    lastClaimKey.current = key;
    playCue("hammer");
  }, [stage, match?.lastRound]);

  useEffect(() => {
    if (stage !== "claim") return;
    const wait = reduceMotion ? 240 : 1150;
    const timer = window.setTimeout(() => setStage("reveal"), wait);
    return () => window.clearTimeout(timer);
  }, [stage, reduceMotion]);

  useEffect(() => {
    if (stage !== "ready") return;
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
      if (spectator) {
        setStage("wait");
        return;
      }
      if (liveRoom.mode === "online" || liveRoom.mode === "computer") {
        const seat = viewerIdRef.current;
        const mine = seat ? playerById(liveMatch, seat) : null;
        const turn = liveMatch.bidTurn ?? "p1";
        setActive(seat ?? turn);
        const floor = liveMatch.minBid ?? 1;
        setAmount(Math.min(Math.max(floor, 1), mine?.cash ?? floor));
        setStage(seat && seat !== turn ? "wait" : "bid");
        return;
      }
      const turn = liveMatch.bidTurn ?? "p1";
      setActive(turn);
      const floor = liveMatch.minBid ?? 1;
      setAmount(Math.min(Math.max(floor, 1), playerById(liveMatch, turn).cash));
      setStage("bid");
    }, reduceMotion ? 180 : 650);
    return () => window.clearTimeout(timer);
  }, [stage, match?.phase, match?.roundIndex, room?.mode, spectator, viewer?.playerId, reduceMotion]);

  useEffect(() => {
    if (!skipFlash) return;
    const timer = window.setTimeout(() => setSkipFlash(null), reduceMotion ? 700 : 1600);
    return () => window.clearTimeout(timer);
  }, [skipFlash, reduceMotion]);

  useEffect(() => {
    if (!match || match.phase !== "bidding") return;
    if (stage === "walkout" || stage === "slam" || stage === "ready" || stage === "claim" || stage === "reveal" || stage === "fill") return;
    const turn = match.bidTurn ?? "p1";
    const floor = match.minBid ?? 1;
    if (spectator) {
      setStage("wait");
      return;
    }
    if (room?.mode === "online" || room?.mode === "computer") {
      const seat = viewer?.playerId;
      setActive(seat ?? turn);
      if (seat && seat !== turn) {
        setStage("wait");
        return;
      }
      const mine = seat ? playerById(match, seat) : playerById(match, turn);
      setAmount((value) => Math.min(Math.max(floor, value), mine.cash));
      setStage("bid");
      return;
    }
    if (stage === "handoff") return;
    setActive(turn);
    const actor = playerById(match, turn);
    setAmount((value) => Math.min(Math.max(floor, value), actor.cash));
    setStage("bid");
  }, [match?.phase, match?.bidTurn, match?.skipOffer, match?.minBid, match?.highBid, room?.mode, spectator, viewer?.playerId, stage, active]);

  useEffect(() => {
    if (bidDraftFocused.current) return;
    setBidDraft(String(amount));
  }, [amount]);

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
    if (round.method === "skip_take") return `${winner} takes ${round.hero.name} for $0.`;
    if (round.method === "discarded") return `${round.hero.name} is discarded. A replacement hits the block.`;
    return `${winner} takes ${round.hero.name} for $${round.paid}.`;
  }, [match]);

  async function lockBid(bidAmount: number) {
    if (!match || !token) return;
    setBusy(true);
    setError("");
    try {
      const next = await placeBid(roomCode, token, bidAmount, room?.mode === "local" ? active : undefined);
      setRoom(next);
      if (next.match?.phase === "bidding" && next.match.bidTurn) {
        if (room?.mode === "local") {
          setActive(next.match.bidTurn);
          setAmount(Math.min(Math.max(next.match.minBid ?? 1, 1), playerById(next.match, next.match.bidTurn).cash));
          setStage("bid");
        } else {
          setStage("wait");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bid failed");
    } finally {
      setBusy(false);
    }
  }

  async function skipCurrent() {
    if (!match || !token) return;
    setBusy(true);
    setError("");
    try {
      const next = await skipHero(roomCode, token, room?.mode === "local" ? active : undefined);
      setRoom(next);
      if (next.match?.phase === "bidding" && next.match.bidTurn && room?.mode === "local") {
        setActive(next.match.bidTurn);
        setAmount(Math.min(Math.max(next.match.minBid ?? 1, 1), playerById(next.match, next.match.bidTurn).cash));
        setStage("bid");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Skip failed");
    } finally {
      setBusy(false);
    }
  }

  async function takeSkipped() {
    if (!match || !token) return;
    setBusy(true);
    setError("");
    try {
      setRoom(await takeFree(roomCode, token, room?.mode === "local" ? active : undefined));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not take this hero");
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

  if (match.battle && !recapSeen) {
    const slots = match.players.flatMap((player) => player.team.map((slot) => ({ player, slot })));
    const expensive = slots.reduce<(typeof slots)[number] | null>(
      (best, item) => (!best || item.slot.paid > best.slot.paid ? item : best),
      null,
    );
    const steals = slots.filter((item) => item.slot.paid === 0);
    const steal = steals.reduce<(typeof slots)[number] | null>(
      (best, item) => (!best || (item.slot.character.power ?? 0) > (best.slot.character.power ?? 0) ? item : best),
      null,
    );
    return (
      <main className="page-shell">
        <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Draft recap</p>
        <h1 className="display mt-2 text-5xl text-white">The war chests are closed</h1>
        <section className="panel mt-6 rounded-3xl p-6">
          <ul className="space-y-3 text-[#e8dcc8]">
            <li>
              Most expensive pickup:{" "}
              {expensive
                ? `${expensive.player.name} paid $${expensive.slot.paid} for ${expensive.slot.character.name}`
                : "none"}
            </li>
            <li>
              Best $0 steal:{" "}
              {steal ? `${steal.player.name} claimed ${steal.slot.character.name} for $0` : "none"}
            </li>
            {match.players.map((player) => {
              const spent = player.unlimitedSkips ? "unlimited" : String(Math.max(0, 2 + player.team.length - (player.skips ?? 0)));
              return (
                <li key={player.id}>
                  {player.name}: ${player.cash} left · skips spent {spent}
                </li>
              );
            })}
          </ul>
          <button
            type="button"
            className="btn-primary mt-6 rounded-full px-6 py-3 uppercase tracking-[0.16em]"
            onClick={() => {
              sessionStorage.setItem(recapSeenKey(roomCode), "1");
              setRecapSeen(true);
            }}
          >
            Enter the battle
          </button>
        </section>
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

  if (stage === "walkout") {
    const left = room.players.find((seat) => seat.playerId === "p1");
    const right = room.players.find((seat) => seat.playerId === "p2");
    return (
      <main className="page-shell">
        <p className="text-xs uppercase tracking-[0.32em] text-[#f0c14b]">Champion walkout</p>
        <div className="walkout-pair mt-5">
          <div>
            {(left?.banners ?? []).map((banner) => (
              <p key={`p1-${banner}`} className="walkout-banner">
                {banner}
              </p>
            ))}
            <h1 className="display mt-2 text-6xl text-white md:text-8xl">{playerById(match, "p1").name}</h1>
          </div>
          <div>
            {(right?.banners ?? []).map((banner) => (
              <p key={`p2-${banner}`} className="walkout-banner is-rival">
                {banner}
              </p>
            ))}
            <h1 className="display mt-2 text-6xl text-[#e10600] md:text-8xl">vs {playerById(match, "p2").name}</h1>
          </div>
        </div>
        <p className="mt-4 text-[#d8cbb6]">The first card hits the block on its own.</p>
      </main>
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

  function toggleMute() {
    unlockAudio();
    const next = !muted;
    setMuted(next);
    setMutedState(next);
  }

  const turnName = match.bidTurn ? playerById(match, match.bidTurn).name : "";
  const highName = match.highBidder ? playerById(match, match.highBidder).name : "";
  const auctioneer =
    match.phase !== "bidding"
      ? ""
      : match.skipOffer
        ? `${turnName} may take ${featured.name} for $0.`
        : match.highBidder
          ? `${turnName} is on the clock. High bid $${match.highBid} by ${highName}.`
          : `${turnName} opens the bid.`;
  const goingOnce = match.phase === "bidding" && secondsLeft !== null && secondsLeft <= 5;
  const slamClass = `slam-flash slam-${slamMotif(featured)}`;
  const stallBanner = stallNotice;

  return (
    <LayoutGroup>
      <motion.main
        className="page-shell arena-shell gap-4"
        onPointerDown={() => unlockAudio()}
        animate={stage === "slam" && !reduceMotion ? { x: [0, -7, 6, -3, 0], y: [0, 3, -2, 0] } : { x: 0, y: 0 }}
        transition={{ duration: 0.42, delay: 0.18 }}
      >
        {stallBanner ? (
          <p className="stall-ping panel rounded-2xl px-4 py-3 text-sm text-white">Your move. {stallBanner}</p>
        ) : null}
        <div className="arena-toolbar flex items-center justify-between gap-3">
          <Link href="/" className="text-xs uppercase tracking-[0.24em] text-[#f0c14b]">
            Power Auction
          </Link>
          <div className="flex items-center gap-3">
            <button type="button" onClick={toggleMute} className="btn-ghost rounded-full px-4 py-2 text-xs uppercase tracking-[0.16em]">
              {muted ? "Sound off" : "Sound on"}
            </button>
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
              {skipFlash ? <div className="skip-flash">{skipFlash}</div> : null}
              {raiseFlash ? <div className="raise-flash">{raiseFlash}</div> : null}
            </div>
          </div>
        </div>
        <div className="arena-share-row flex flex-wrap items-center justify-between gap-3">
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
          {stage === "slam" && !reduceMotion ? <div className={slamClass} /> : null}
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
              {auctioneer ? (
                <p className={`auctioneer-strip ${goingOnce ? "is-hot" : ""}`}>
                  {goingOnce ? `Going once. ${auctioneer}` : auctioneer}
                </p>
              ) : null}
              <div className="arena-card-stage relative flex min-h-[360px] w-full items-center justify-center py-2">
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

              <div className="panel arena-bid-dock w-full rounded-3xl p-4 md:p-5">
                <AnimatePresence mode="wait">
                  {stage === "slam" ? (
                    <motion.p key="slam-copy" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="display text-center text-3xl text-white">
                      {match.replacedHero
                        ? "Replacement card slam."
                        : showRating
                          ? "Card slam. Ratings are open."
                          : "Card slam. Ratings stay sealed."}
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
                                : "The auction opens on its own."}
                      </p>
                    </motion.div>
                  ) : null}

                  {stage === "bid" ? (
                    <motion.div key="bid" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
                      <p className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">
                        {match.skipOffer ? "Skipped hero" : match.highBidder ? "Open raise" : "Opening bid"}
                      </p>
                      <h2 className="display text-3xl text-white md:text-4xl">
                        {match.skipOffer
                          ? `${activePlayer.name}, take this hero for $0 or skip`
                          : `${activePlayer.name}, ${match.highBidder ? "raise" : "open"} the bid`}
                      </h2>
                      <p className="arena-bid-help mt-1 text-sm text-[#b7aa96]">
                        High bid {match.highBidder ? `$${match.highBid}` : "none yet"}. Purse ${activePlayer.cash}.{" "}
                        {activePlayer.unlimitedSkips ? "Unlimited skips." : `${activePlayer.skips ?? 0} skips left.`}
                      </p>
                      {match.bidTicker?.length ? (
                        <ul className="mt-3 space-y-1 text-sm text-[#d8cbb6]">
                          {match.bidTicker.map((tick, index) => (
                            <li key={`${tick.playerId}-${tick.amount}-${index}`}>
                              {tick.name} raised to ${tick.amount}
                            </li>
                          ))}
                        </ul>
                      ) : null}
                      {match.skipOffer ? null : (
                        <>
                          <input
                            type="range"
                            min={Math.min(match.minBid ?? 1, activePlayer.cash)}
                            max={Math.max(activePlayer.cash, match.minBid ?? 1)}
                            value={Math.min(Math.max(amount, match.minBid ?? 1), activePlayer.cash)}
                            onChange={(event) => {
                              const next = Number(event.target.value);
                              setAmount(next);
                              setBidDraft(String(next));
                            }}
                            className="mt-4 w-full accent-[#e10600]"
                          />
                          <div className="mt-3 grid gap-3 md:grid-cols-[1fr_140px] md:items-end">
                            <div className="display text-5xl text-[#f0c14b]">${amount}</div>
                            <label className="block">
                              <span className="text-xs uppercase tracking-[0.22em] text-[#b7aa96]">Type a bid</span>
                              <input
                                type="number"
                                inputMode="numeric"
                                min={match.minBid ?? 1}
                                max={activePlayer.cash}
                                step={1}
                                value={bidDraft}
                                onFocus={() => {
                                  bidDraftFocused.current = true;
                                }}
                                onChange={(event) => {
                                  const raw = event.target.value;
                                  setBidDraft(raw);
                                  if (raw.trim() === "") return;
                                  const next = Number(raw);
                                  if (!Number.isFinite(next)) return;
                                  setAmount(Math.floor(next));
                                }}
                                onBlur={() => {
                                  bidDraftFocused.current = false;
                                  const floor = match.minBid ?? 1;
                                  const typed = Number(bidDraft);
                                  const next = Number.isFinite(typed)
                                    ? Math.min(Math.max(Math.floor(typed), floor), activePlayer.cash)
                                    : floor;
                                  setAmount(next);
                                  setBidDraft(String(next));
                                }}
                                onKeyDown={(event) => {
                                  if (event.key !== "Enter") return;
                                  event.preventDefault();
                                  const floor = match.minBid ?? 1;
                                  const typed = Number(bidDraft);
                                  const next = Number.isFinite(typed)
                                    ? Math.min(Math.max(Math.floor(typed), floor), activePlayer.cash)
                                    : floor;
                                  setAmount(next);
                                  setBidDraft(String(next));
                                  if (next >= floor && next <= activePlayer.cash) void lockBid(next);
                                }}
                                className="field-input mt-2"
                                aria-label="Type a bid amount"
                              />
                            </label>
                          </div>
                          <div className="mt-3 flex flex-wrap gap-2">
                            {[
                              match.minBid ?? 1,
                              Math.min(activePlayer.cash, (match.minBid ?? 1) + 5),
                              Math.min(activePlayer.cash, (match.minBid ?? 1) + 10),
                              activePlayer.cash,
                            ]
                              .filter((chip, index, list) => chip >= (match.minBid ?? 1) && list.indexOf(chip) === index)
                              .map((chip) => (
                                <button
                                  key={chip}
                                  type="button"
                                  className="btn-ghost rounded-full px-3 py-1 text-xs uppercase tracking-[0.14em]"
                                  onClick={() => {
                                    setAmount(chip);
                                    setBidDraft(String(chip));
                                  }}
                                >
                                  {chip === activePlayer.cash ? "All in" : chip === (match.minBid ?? 1) ? `$${chip}` : `+$${chip - (match.minBid ?? 1)}`}
                                </button>
                              ))}
                          </div>
                          <p className="arena-bid-help mt-2 text-sm text-[#b7aa96]">
                            Use the slider or type any whole dollar from ${match.minBid ?? 1} to ${activePlayer.cash}. Press Enter to lock it.
                          </p>
                          <p className="mt-2 text-sm text-[#d8cbb6]">
                            After this bid: ${Math.max(0, activePlayer.cash - amount)} left.
                          </p>
                          {activePlayer.cash - amount < 4 * Math.max(0, (match.teamCap ?? 5) - activePlayer.team.length - 1) ? (
                            <p className="mt-1 text-sm text-[#ff7a73]">
                              This bid leaves less than $4 for each remaining empty roster slot.
                            </p>
                          ) : null}
                        </>
                      )}
                      <div className="mt-4 flex flex-wrap gap-3">
                        {match.skipOffer ? (
                          <button disabled={busy} onClick={() => void takeSkipped()} className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em]">
                            Take for $0
                          </button>
                        ) : (
                          <button
                            disabled={busy || amount < (match.minBid ?? 1) || amount > activePlayer.cash}
                            onClick={() => lockBid(amount)}
                            className="btn-primary rounded-full px-6 py-3 uppercase tracking-[0.16em] disabled:opacity-50"
                          >
                            {match.highBidder ? `Raise to $${amount}` : `Bid $${amount}`}
                          </button>
                        )}
                        <button
                          disabled={busy || (!activePlayer.unlimitedSkips && (activePlayer.skips ?? 0) <= 0)}
                          onClick={() => void skipCurrent()}
                          className="btn-ghost rounded-full px-6 py-3 uppercase tracking-[0.16em] disabled:opacity-50"
                        >
                          Skip
                        </button>
                      </div>
                    </motion.div>
                  ) : null}

                  {stage === "handoff" ? (
                    <motion.div key="handoff" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="display text-4xl text-white">Your turn</p>
                      <p className="mt-2 text-[#d8cbb6]">{activePlayer.name}, the next raise or skip is yours.</p>
                      <button
                        onClick={() => {
                          const floor = match.minBid ?? 1;
                          setAmount(Math.min(Math.max(floor, 1), activePlayer.cash));
                          setStage("bid");
                        }}
                        className="btn-primary mt-5 rounded-full px-6 py-3 uppercase tracking-[0.16em]"
                      >
                        I am {activePlayer.name}
                      </button>
                    </motion.div>
                  ) : null}

                  {stage === "wait" ? (
                    <motion.div key="wait" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
                      <p className="display text-3xl text-white">
                        {spectator
                          ? "Watching the live auction"
                          : match.skipOffer
                            ? `${playerById(match, match.bidTurn ?? "p1").name} may take this hero for $0`
                            : `${playerById(match, match.bidTurn ?? "p1").name} is on the clock`}
                      </p>
                      <p className="mt-2 text-[#d8cbb6]">
                        High bid {match.highBidder ? `$${match.highBid} by ${playerById(match, match.highBidder).name}` : "none yet"}
                      </p>
                      {match.bidTicker?.length ? (
                        <ul className="mt-3 space-y-1 text-sm text-[#d8cbb6]">
                          {match.bidTicker.map((tick, index) => (
                            <li key={`${tick.playerId}-${tick.amount}-${index}`}>
                              {tick.name} raised to ${tick.amount}
                            </li>
                          ))}
                        </ul>
                      ) : null}
                    </motion.div>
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
