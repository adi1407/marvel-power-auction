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
        <>
          <Image
            src={hero.imageUrl}
            alt=""
            fill
            unoptimized
            aria-hidden
            className="scale-110 object-cover object-center opacity-35 blur-md"
            sizes="(max-width: 768px) 100vw, 420px"
          />
          <Image
            src={hero.imageUrl}
            alt={hero.name}
            fill
            unoptimized
            priority={priority}
            className="object-contain object-center p-1"
            sizes="(max-width: 768px) 100vw, 420px"
          />
        </>
      ) : (
        <div className="flex h-full items-center justify-center text-sm text-[#b7aa96]">
          No portrait
        </div>
      )}
    </div>
  );
}
