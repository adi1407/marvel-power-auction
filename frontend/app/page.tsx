import Link from "next/link";
import { HallPresence } from "@/components/HallPresence";
import { HallStrip } from "@/components/HallStrip";

const RULES = [
  "Each champion starts with $100. Ten heroes from a mixed MCU and comics roster hit the block.",
  "Heroes appear one at a time. Champion One opens odd cards and Champion Two opens even cards. The opener has 15 seconds to bid at least $1, or Skip.",
  "After every raise, the other champion has 5 seconds to bid strictly higher, or Skip. A raise must beat the live high bid and stay within remaining cash.",
  "If the clock misses after a live high bid, the high bidder takes the hero and pays. If the opener misses or skips, the rival may take that hero for $0 or also Skip.",
  "If both skip, the hero is discarded and a replacement is drawn so both teams can still reach five.",
  "Each champion starts with 2 skips. Each hero won in the draft adds 1 skip. Skip after a live high bid drops out, and the high bidder wins at that bid.",
  "A team holds five heroes. Once one roster is full, every remaining card flies to the rival one by one.",
  "When both rosters are full, ratings and forms unseal and the five heroes battle in the order they were claimed.",
  "Each hero’s health equals that hero’s power. Both active fighters strike at once. A hero at 0 falls and stays out.",
  "The next remaining hero walks in and the other fighter keeps leftover health. The champion whose five heroes all fall loses.",
  "The battle winner takes the match. A both win is recorded when that champion also drafted the higher average power.",
  "Hall rank uses battle wins, then both wins, then average selected power.",
  "Card ratings and hidden forms stay sealed until the battle. Study the hero, then bid.",
  "If a champion leaves or stays disconnected, the remaining champion wins the match.",
  "Play on one device, face the computer, or share a room code. Two champions draft, and three spectators can watch.",
];

export default function Home() {
  return (
    <main className="page-shell">
      <HallStrip />
      <div className="mt-6">
        <HallPresence />
      </div>
      <p className="hall-kicker text-xs uppercase tracking-[0.42em] text-[#f0c14b]">Two-player draft arena</p>
      <h1 className="display mt-3 text-6xl leading-none text-white md:text-8xl">
        Marvel
        <span className="block text-[#e10600]">Power Auction</span>
      </h1>
      <p className="mt-5 max-w-2xl text-lg text-[#d8cbb6]">
        Bid like a war room. Draft gods, street legends, and everything between.
        Draft five heroes, then watch them battle. Health is power, and the champion left standing takes the hall.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/play" className="btn-primary rounded-full px-7 py-3 text-lg uppercase tracking-[0.18em]">
          Start the draft
        </Link>
        <Link href="/join" className="btn-ghost rounded-full px-7 py-3 text-lg uppercase tracking-[0.18em]">
          Join with invite
        </Link>
        <a href="#rules" className="btn-ghost rounded-full px-7 py-3 text-lg uppercase tracking-[0.18em]">
          How it plays
        </a>
      </div>

      <section className="mt-14 grid gap-4 md:grid-cols-3">
        {[
          ["164", "Rated fighters"],
          ["5", "Heroes per team"],
          ["$100", "War chest"],
        ].map(([value, label]) => (
          <div key={label} className="panel rounded-3xl p-6">
            <div className="display text-5xl text-[#f0c14b]">{value}</div>
            <div className="mt-1 uppercase tracking-[0.2em] text-[#b7aa96]">{label}</div>
          </div>
        ))}
      </section>

      <section id="rules" className="panel mt-10 rounded-3xl p-6 md:p-8">
        <h2 className="display text-4xl text-white">House rules</h2>
        <div className="gold-line my-4" />
        <ol className="space-y-3 text-[#e8dcc8]">
          {RULES.map((rule, index) => (
            <li key={rule} className="flex gap-3">
              <span className="display text-2xl text-[#e10600]">{index + 1}</span>
              <span>{rule}</span>
            </li>
          ))}
        </ol>
        <p className="mt-6 text-sm text-[#b7aa96]">
          Unofficial fan project. Character ratings are a curated game scale, not an official Marvel ranking.
          Portraits come from Wikimedia sources.
        </p>
      </section>
    </main>
  );
}
