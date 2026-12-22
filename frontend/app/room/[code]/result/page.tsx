import { Suspense } from "react";
import { ResultView } from "@/components/ResultView";

async function ResultLoader({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <ResultView matchId={code.toUpperCase()} />;
}

export default function RoomResultPage({ params }: { params: Promise<{ code: string }> }) {
  return (
    <Suspense fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">The hall is reading the field...</main>}>
      <ResultLoader params={params} />
    </Suspense>
  );
}
