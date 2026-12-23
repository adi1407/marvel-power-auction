"use client";

import { useEffect, useState } from "react";
import { invitePath } from "@/lib/roomCode";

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

export function ShareRoom({ code, autoCopy = false }: { code: string; autoCopy?: boolean }) {
  const [copied, setCopied] = useState(false);
  const [shareNote, setShareNote] = useState("");
  const path = invitePath(code);

  function markCopied(note = "") {
    setCopied(true);
    setShareNote(note);
    window.setTimeout(() => setCopied(false), 1600);
  }

  function inviteUrl() {
    return `${window.location.origin}${path}`;
  }

  useEffect(() => {
    if (!autoCopy) return;
    const url = `${window.location.origin}${invitePath(code)}`;
    writeClipboard(url)
      .then(() => {
        setCopied(true);
        setShareNote("Invite link copied. The other player can open it and the room code fills in.");
      })
      .catch(() => {
        setShareNote("Share the invite link so the room code fills in automatically.");
      });
  }, [autoCopy, code]);

  async function share() {
    const url = inviteUrl();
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
      await writeClipboard(url);
      markCopied("Invite link copied. The room code fills in when they open it.");
    } catch {
      setShareNote("Send the invite link so the room code fills in automatically.");
    }
  }

  async function copyCode() {
    try {
      await writeClipboard(code);
      markCopied("Room code copied.");
    } catch {
      setShareNote("Send the invite link so the room code fills in automatically.");
    }
  }

  async function copyInvite() {
    try {
      await writeClipboard(inviteUrl());
      markCopied("Invite link copied. The room code fills in when they open it.");
    } catch {
      setShareNote("Send the invite link so the room code fills in automatically.");
    }
  }

  return (
    <div className="panel share-room">
      <div className="min-w-0">
        <p className="text-[10px] uppercase tracking-[0.24em] text-[#b7aa96]">Room code</p>
        <button type="button" onClick={copyCode} className="display text-left text-3xl tracking-[0.28em] text-[#f0c14b]">
          {code}
        </button>
        <button type="button" onClick={copyInvite} className="mt-1 block max-w-full truncate text-left text-xs text-[#d8cbb6]">
          {path}
        </button>
        {shareNote ? <p className="mt-2 max-w-md text-xs text-[#d8cbb6]">{shareNote}</p> : null}
      </div>
      <div className="share-room-actions">
        <button type="button" onClick={copyInvite} className="btn-ghost rounded-full px-4 py-2 text-sm uppercase tracking-[0.14em]">
          {copied ? "Copied" : "Copy invite"}
        </button>
        <button type="button" onClick={share} className="btn-primary rounded-full px-4 py-2 text-sm uppercase tracking-[0.14em]">
          Share room
        </button>
      </div>
    </div>
  );
}
