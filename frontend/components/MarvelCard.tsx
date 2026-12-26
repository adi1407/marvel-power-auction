"use client";

import { HeroPortrait } from "@/components/HeroPortrait";
import type { Character } from "@/lib/types";

type Props = {
  hero: Character;
  variant?: "full" | "mini";
  owner?: string;
  paid?: number;
  priority?: boolean;
  showRating?: boolean;
  showForm?: boolean;
};

export function MarvelCard({
  hero,
  variant = "full",
  owner,
  paid,
  priority,
  showRating = false,
  showForm = false,
}: Props) {
  const mini = variant === "mini";
  const revealed = Boolean(showRating && hero.tier);
  const tierClass = revealed ? `tier-${hero.tier}` : "tier-hidden";
  const formLabel = showForm && hero.form ? hero.form : "Form sealed";

  return (
    <article className={`marvel-card ${tierClass} ${revealed ? "is-revealed" : "is-sealed"} ${mini ? "marvel-card-mini" : "marvel-card-full"}`}>
      <div className="marvel-card-foil" />
      <div className="marvel-card-inner">
        <header className="marvel-card-head">
          <div className="min-w-0">
            <p className="marvel-card-kicker">{hero.continuity}</p>
            <h3 className="display marvel-card-name">{hero.name}</h3>
            {!mini ? <p className="marvel-card-alias">{hero.alias}</p> : null}
            <p className="marvel-card-form">{formLabel}</p>
            {showRating && hero.role ? <p className="marvel-card-role">{hero.role}</p> : null}
          </div>
          {showRating && hero.power != null ? (
            <div className="marvel-card-power">
              <span>PWR</span>
              <strong className="display">{hero.power}</strong>
            </div>
          ) : (
            <div className="marvel-card-power">
              <span>SEALED</span>
              <strong className="display">?</strong>
            </div>
          )}
        </header>

        <div className="marvel-card-art">
          <HeroPortrait hero={hero} priority={priority} className="h-full w-full" />
          {!mini ? <div className="marvel-card-art-fade" /> : null}
          {showRating && hero.tier ? <span className="marvel-card-tier">{hero.tier}</span> : null}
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
            {hero.continuity}
            {showRating && hero.power != null ? ` · ${hero.power}` : ""}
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
