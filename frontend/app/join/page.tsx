import { Suspense } from "react";
import { JoinForm } from "./JoinForm";

async function JoinLoader({ searchParams }: { searchParams: Promise<{ code?: string }> }) {
  const params = await searchParams;
  return <JoinForm initialCode={(params.code ?? "").toUpperCase()} />;
}

export default function JoinPage({ searchParams }: { searchParams: Promise<{ code?: string }> }) {
  return (
    <Suspense fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">Opening the gate...</main>}>
      <JoinLoader searchParams={searchParams} />
    </Suspense>
  );
}
