import { Suspense } from "react";
import { JoinForm } from "../JoinForm";

async function JoinCodeLoader({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <JoinForm initialCode={code.toUpperCase()} />;
}

export default function JoinCodePage({ params }: { params: Promise<{ code: string }> }) {
  return (
    <Suspense fallback={<main className="grid flex-1 place-items-center text-[#f0c14b]">Opening the gate...</main>}>
      <JoinCodeLoader params={params} />
    </Suspense>
  );
}
