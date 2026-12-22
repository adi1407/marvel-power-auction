import Link from "next/link";

const RULES = [
  "Each champion starts with $100. Ten heroes from a mixed MCU and comics roster hit the block.",
  "Heroes appear one at a time. Both players lock a secret bid, or pass.",
  "Highest bid takes the hero and pays. Equal bids go to a coin toss.",
  "If both pass, the toss winner may take the hero for free or assign them to the rival.",
  "When a champion is named Adi, that champion calls the toss instead of leaving it to chance.",
  "A team holds five heroes. Once one roster is full, every remaining card flies to the rival one by one.",
  "The higher average power wins. A weak pickup can sink a roster.",
  "Card ratings stay sealed until the verdict. Study the hero, then bid.",
  "Play on one device, or share a room code. Two champions draft, and three spectators can watch.",
];

export default function Home() {
  return (
    <main className="relative mx-auto flex w-full max-w-6xl flex-1 flex-col px-5 py-10 md:px-8 md:py-16">
      <p className="text-xs uppercase tracking-[0.42em] text-[#f0c14b]">Two-player draft arena</p>
      <h1 className="display mt-3 text-6xl leading-none text-white md:text-8xl">
        Marvel
        <span className="block text-[#e10600]">Power Auction</span>
      </h1>
      <p className="mt-5 max-w-2xl text-lg text-[#d8cbb6]">
        Bid like a war room. Draft gods, street legends, and everything between.
        The verdict is not who spent more. It is who finished with the stronger average.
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
