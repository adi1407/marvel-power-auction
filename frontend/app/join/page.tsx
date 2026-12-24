import { Suspense } from "react";
import { StatusScreen } from "@/components/StatusPanel";
import { JoinForm } from "./JoinForm";

async function JoinLoader({ searchParams }: { searchParams: Promise<{ code?: string }> }) {
  const params = await searchParams;
  return <JoinForm initialCode={(params.code ?? "").toUpperCase()} />;
}

export default function JoinPage({ searchParams }: { searchParams: Promise<{ code?: string }> }) {
  return (
    <Suspense fallback={<StatusScreen message="Opening the gate..." />}>
      <JoinLoader searchParams={searchParams} />
    </Suspense>
  );
}
