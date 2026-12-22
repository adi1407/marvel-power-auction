"use client";

import { useState } from "react";

async function writeClipboard(value: string) {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(value);
      return;
    } catch {
      // Fall through to the legacy copy path when clipboard permission is blocked.
    }
  }

  const field = document.createElement("textarea");
  field.value = value;
  field.setAttribute("readonly", "");
  field.style.position = "fixed";
  field.style.left = "-9999px";
  document.body.appendChild(field);
  field.select();
  document.execCommand("copy");
  document.body.removeChild(field);
}

export function ShareRoom({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  const [shareNote, setShareNote] = useState("");
  const path = `/join?code=${code}`;

  function markCopied() {
    setCopied(true);
    setShareNote("");
    window.setTimeout(() => setCopied(false), 1600);
  }

  async function share() {
    const url = `${window.location.origin}${path}`;
    const text = `Join my Marvel Power Auction room with code ${code}`;
    if (navigator.share) {
      try {
        await navigator.share({ title: "Marvel Power Auction", text, url });
        return;
      } catch {
        // Fall through to clipboard if the share sheet is cancelled or unavailable.
      }
    }
    try {
      await writeClipboard(`${text} ${url}`);
      markCopied();
    } catch {
      setShareNote("Copy the room code and send it to the other players.");
    }
  }

  async function copyCode() {
    try {
      await writeClipboard(code);
      markCopied();
    } catch {
      setShareNote("Copy the room code and send it to the other players.");
    }
  }

  return (
    <div className="panel flex flex-wrap items-center justify-between gap-3 rounded-3xl px-4 py-3">
      <div>
        <p className="text-[10px] uppercase tracking-[0.24em] text-[#b7aa96]">Room code</p>
        <p className="display text-3xl tracking-[0.28em] text-[#f0c14b]">{code}</p>
        {shareNote ? <p className="mt-1 text-xs text-[#d8cbb6]">{shareNote}</p> : null}
      </div>
      <div className="flex flex-wrap gap-2">
        <button onClick={copyCode} className="btn-ghost rounded-full px-4 py-2 text-sm uppercase tracking-[0.14em]">
          {copied ? "Copied" : "Copy code"}
        </button>
        <button onClick={share} className="btn-primary rounded-full px-4 py-2 text-sm uppercase tracking-[0.14em]">
          Share room
        </button>
      </div>
    </div>
  );
}
