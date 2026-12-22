"use client";

import Image from "next/image";
import type { Character } from "@/lib/types";

type Props = {
  hero: Character;
  className?: string;
  priority?: boolean;
};

export function HeroPortrait({ hero, className, priority }: Props) {
  return (
    <div className={`relative overflow-hidden bg-[#1a1012] ${className ?? ""}`}>
      {hero.imageUrl ? (
        <Image
          src={hero.imageUrl}
          alt={hero.name}
          fill
          unoptimized
          priority={priority}
          className="object-cover object-[center_18%]"
          sizes="(max-width: 768px) 100vw, 420px"
        />
      ) : (
        <div className="flex h-full items-center justify-center text-sm text-[#b7aa96]">
          No portrait
        </div>
      )}
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black via-black/10 to-transparent" />
    </div>
  );
}
