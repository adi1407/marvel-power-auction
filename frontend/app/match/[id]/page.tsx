import { Suspense } from "react";
import { MatchArena } from "@/components/MatchArena";

async function MatchLoader({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <MatchArena matchId={id} />;
}

export default function MatchPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">Lighting the arena...</main>}>
      <MatchLoader params={params} />
    </Suspense>
  );
}
