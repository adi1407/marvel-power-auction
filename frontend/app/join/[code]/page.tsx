import { Suspense } from "react";
import { StatusScreen } from "@/components/StatusPanel";
import { JoinForm } from "../JoinForm";

async function JoinCodeLoader({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <JoinForm initialCode={code.toUpperCase()} />;
}

export default function JoinCodePage({ params }: { params: Promise<{ code: string }> }) {
  return (
    <Suspense fallback={<StatusScreen message="Opening the gate..." />}>
      <JoinCodeLoader params={params} />
    </Suspense>
  );
}
