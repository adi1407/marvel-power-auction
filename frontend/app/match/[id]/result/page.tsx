import { Suspense } from "react";
import { ResultView } from "@/components/ResultView";

async function ResultLoader({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ResultView matchId={id} />;
}

export default function ResultPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense
      fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">The hall is reading the field...</main>}
    >
      <ResultLoader params={params} />
    </Suspense>
  );
}
