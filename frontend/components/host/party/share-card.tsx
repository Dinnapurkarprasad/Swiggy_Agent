"use client";

import { ExternalLink, Link2, Lock, MessageCircle } from "lucide-react";

import { CopyButton } from "@/components/host/copy-button";
import { useNow } from "@/lib/hooks/use-now";
import type { PartyDetail } from "@/lib/types/party";

const LINK_BUTTON =
  "inline-flex min-h-10 items-center gap-2 rounded-lg border border-line-strong px-3.5 py-2 text-sm font-medium text-paper transition-colors hover:border-subtle";

// The guest link, with copy / WhatsApp / open. Guests need no login.
export function ShareCard({ party }: { party: PartyDetail }) {
  const now = useNow(60_000);
  const deadlinePassed =
    party.rsvp_deadline !== null && new Date(party.rsvp_deadline).getTime() < now;
  const open = party.status === "collecting" && !deadlinePassed;
  const invite = `You're invited to ${party.name}! Tell me what you'd like to eat (takes a minute): ${party.guest_url}`;

  return (
    <section className="flex flex-col gap-4 rounded-[18px] border border-line bg-panel p-5 sm:p-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 text-[18px]">
          <Link2 className="size-[18px] text-brand" aria-hidden /> Guest link
        </h2>
        <span
          className={
            open
              ? "rounded-full border border-ok/40 px-2.5 py-0.5 font-mono text-[11px] text-ok"
              : "rounded-full border border-line px-2.5 py-0.5 font-mono text-[11px] text-subtle"
          }
        >
          {open ? "open" : "closed"}
        </span>
      </div>
      <p className="break-all rounded-xl border border-line bg-ink px-3.5 py-3 font-mono text-[13px] text-paper select-all">
        {party.guest_url}
      </p>
      <div className="flex flex-wrap gap-2">
        <CopyButton text={party.guest_url} />
        <a
          href={`https://wa.me/?text=${encodeURIComponent(invite)}`}
          target="_blank"
          rel="noopener noreferrer"
          className={LINK_BUTTON}
        >
          <MessageCircle className="size-4" aria-hidden /> WhatsApp
        </a>
        <a href={party.guest_url} target="_blank" rel="noopener noreferrer" className={LINK_BUTTON}>
          <ExternalLink className="size-4" aria-hidden /> Open
        </a>
      </div>
      {!open && (
        <p className="flex items-start gap-2 text-[13px] leading-[1.5] text-subtle">
          <Lock className="mt-0.5 size-3.5 flex-none" aria-hidden />
          {deadlinePassed && party.status === "collecting"
            ? "The RSVP deadline has passed, so guests can't answer any more."
            : "Guests can't answer while the agent is planning or ordering."}
        </p>
      )}
    </section>
  );
}
