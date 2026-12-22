"use client";

import { useEffect, useState } from "react";
import { HeroPortrait } from "@/components/HeroPortrait";
import type { Character } from "@/lib/types";

type Props = {
  hero: Character;
  variant?: "full" | "mini";
  owner?: string;
  paid?: number;
  priority?: boolean;
  animatePower?: boolean;
};

function useCountUp(target: number, enabled: boolean) {
  const [value, setValue] = useState(enabled ? 0 : target);

  useEffect(() => {
    if (!enabled) {
      setValue(target);
      return;
    }
    setValue(0);
    const started = performance.now();
    const duration = 700;
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min(1, (now - started) / duration);
      setValue(Math.round(target * progress));
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, enabled]);

  return value;
}

export function MarvelCard({
  hero,
  variant = "full",
  owner,
  paid,
  priority,
  animatePower = false,
}: Props) {
  const power = useCountUp(hero.power, animatePower && variant === "full");
  const mini = variant === "mini";

  return (
    <article className={`marvel-card tier-${hero.tier} ${mini ? "marvel-card-mini" : "marvel-card-full"}`}>
      <div className="marvel-card-foil" />
      <div className="marvel-card-inner">
        <header className="marvel-card-head">
          <div>
            <p className="marvel-card-kicker">{hero.continuity}</p>
            <h3 className="display marvel-card-name">{hero.name}</h3>
            {!mini ? <p className="marvel-card-alias">{hero.alias}</p> : null}
          </div>
          <div className="marvel-card-power">
            <span>PWR</span>
            <strong className="display">{power}</strong>
          </div>
        </header>

        <div className="marvel-card-art">
          <HeroPortrait hero={hero} priority={priority} className="h-full w-full" />
          <div className="marvel-card-art-fade" />
          <span className="marvel-card-tier">{hero.tier}</span>
        </div>

        {!mini ? (
          <>
            <p className="marvel-card-blurb">{hero.blurb}</p>
            <ul className="marvel-card-abilities">
              {hero.abilities.map((ability) => (
                <li key={ability}>{ability}</li>
              ))}
            </ul>
          </>
        ) : (
          <p className="marvel-card-mini-meta">
            {hero.continuity} · {hero.power}
            {typeof paid === "number" ? ` · $${paid}` : ""}
          </p>
        )}

        <footer className="marvel-card-foot">
          {owner ? <span className="marvel-card-owner">Claimed by {owner}</span> : <span>Marvel Power Auction</span>}
        </footer>
      </div>
    </article>
  );
}
