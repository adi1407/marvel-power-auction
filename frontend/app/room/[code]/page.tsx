import { Suspense } from "react";
import { MatchArena } from "@/components/MatchArena";

async function RoomLoader({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <MatchArena roomCode={code.toUpperCase()} />;
}

export default function RoomPage({ params }: { params: Promise<{ code: string }> }) {
  return (
    <Suspense fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">Lighting the arena...</main>}>
      <RoomLoader params={params} />
    </Suspense>
  );
}
