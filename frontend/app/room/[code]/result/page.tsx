import { Suspense } from "react";
import { ResultView } from "@/components/ResultView";
import { StatusScreen } from "@/components/StatusPanel";

async function ResultLoader({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <ResultView matchId={code.toUpperCase()} />;
}

export default function RoomResultPage({ params }: { params: Promise<{ code: string }> }) {
  return (
    <Suspense fallback={<StatusScreen message="The hall is reading the field..." />}>
      <ResultLoader params={params} />
    </Suspense>
  );
}
