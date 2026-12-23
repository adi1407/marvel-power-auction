"use client";

import { useEffect, useRef, useState } from "react";
import { loginGoogle } from "@/lib/api";
import { saveAuth } from "@/lib/auth";

type GoogleAccounts = {
  id: {
    initialize: (config: { client_id: string; callback: (response: { credential: string }) => void }) => void;
    renderButton: (parent: HTMLElement, options: Record<string, string>) => void;
  };
};

declare global {
  interface Window {
    google?: { accounts: GoogleAccounts };
  }
}

export function GoogleSignIn() {
  const buttonRef = useRef<HTMLDivElement>(null);
  const [error, setError] = useState("");
  const clientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID ?? "";

  useEffect(() => {
    if (!clientId || !buttonRef.current) return;
    let cancelled = false;

    async function handleCredential(credential: string) {
      try {
        const result = await loginGoogle(credential);
        if (!cancelled) saveAuth(result.token, result.user);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Google sign-in failed");
      }
    }

    function render() {
      if (!window.google || !buttonRef.current) return;
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: (response) => {
          void handleCredential(response.credential);
        },
      });
      buttonRef.current.innerHTML = "";
      window.google.accounts.id.renderButton(buttonRef.current, {
        theme: "outline",
        size: "medium",
        shape: "pill",
        text: "signin_with",
      });
    }

    if (window.google) {
      render();
      return () => {
        cancelled = true;
      };
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = render;
    document.body.appendChild(script);
    return () => {
      cancelled = true;
    };
  }, [clientId]);

  if (!clientId) {
    return <p className="text-xs uppercase tracking-[0.14em] text-[#b7aa96]">Add Google Client ID</p>;
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <div ref={buttonRef} className="min-h-9 min-w-[168px]" />
      {error ? <p className="text-xs text-[#ff7a73]">{error}</p> : null}
    </div>
  );
}
