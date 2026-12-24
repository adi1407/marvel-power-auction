import { Suspense } from "react";
import { MatchArena } from "@/components/MatchArena";
import { StatusScreen } from "@/components/StatusPanel";

async function RoomLoader({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <MatchArena roomCode={code.toUpperCase()} />;
}

export default function RoomPage({ params }: { params: Promise<{ code: string }> }) {
  return (
    <Suspense fallback={<StatusScreen message="Lighting the arena..." />}>
      <RoomLoader params={params} />
    </Suspense>
  );
}
