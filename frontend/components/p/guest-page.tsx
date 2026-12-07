"use client";

import { CalendarDays, Check, CircleAlert, Clock, Link2Off } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Wordmark } from "@/components/landing/wordmark";
import { GuestForm } from "@/components/p/guest-form";
import { ApiError } from "@/lib/http";
import { usePublicParty } from "@/lib/mutations/parties";
import type { GuestResponseCreated } from "@/lib/types/guest";
import type { PartyPublic } from "@/lib/types/party";
import { cn } from "@/lib/utils";

// Shown in the guest's own timezone, e.g. "Sat, 12 Dec, 7:30 pm".
const DATE_TIME = new Intl.DateTimeFormat("en-IN", {
  weekday: "short",
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
});

function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso));
}

// Public guest page: loads the party, then shows the form, a "closed" or "not found" notice,
// or the thank-you screen after submitting.
export function GuestPage({ partyId }: { partyId: string }) {
  const party = usePublicParty(partyId);
  const [submitted, setSubmitted] = useState<GuestResponseCreated | null>(null);

  return (
    <GuestShell>
      {submitted ? (
        <Notice
          icon={<Check className="size-5" aria-hidden />}
          tone="ok"
          title={`Thanks, ${submitted.name}. You're on the list.`}
          text="Your host can see your preferences now. The agent plans the food around them, so there's nothing else to do."
        />
      ) : party.isPending ? (
        <GuestPageSkeleton />
      ) : party.isError ? (
        party.error instanceof ApiError && [404, 422].includes(party.error.status) ? (
          <Notice
            icon={<Link2Off className="size-5" aria-hidden />}
            title="We couldn't find this party."
            text="The link may be incomplete. Check it with your host."
          />
        ) : (
          <Notice
            icon={<CircleAlert className="size-5" aria-hidden />}
            tone="danger"
            title="Couldn't load the party."
            text="Check your connection and try again."
            action={
              <button
                type="button"
                onClick={() => void party.refetch()}
                className="inline-flex min-h-11 items-center rounded-xl border border-line-strong px-[18px] py-3 text-sm font-medium text-paper transition-colors hover:border-subtle hover:text-white"
              >
                Try again
              </button>
            }
          />
        )
      ) : (
        <>
          <PartyHeader party={party.data} />
          {party.data.accepting_responses ? (
            <div className="rounded-[18px] border border-line bg-panel p-5 sm:p-7">
              <GuestForm partyId={partyId} onSubmitted={setSubmitted} />
            </div>
          ) : (
            <Notice
              icon={<Clock className="size-5" aria-hidden />}
              tone="warn"
              title="This party isn't taking responses anymore."
              text="If you still want to share what you eat, message your host directly."
            />
          )}
        </>
      )}
    </GuestShell>
  );
}

function GuestShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-svh flex-col bg-ink text-paper">
      <header className="mx-auto flex w-full max-w-xl items-baseline gap-2.5 px-5 py-6 sm:px-8">
        <Link href="/" aria-label="Dawat home" className="flex items-baseline gap-2.5">
          <Wordmark className="text-[24px]" />
          <span className="rounded border border-line px-1.5 py-0.5 font-mono text-[11px] text-subtle">
            agent
          </span>
        </Link>
      </header>
      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col gap-8 px-5 pb-16 pt-4 sm:px-8">
        {children}
      </main>
    </div>
  );
}

function PartyHeader({ party }: { party: PartyPublic }) {
  return (
    <section>
      <p className="font-mono text-[13px] text-brand">{"// you're invited"}</p>
      <h1 className="mt-3 text-[34px] leading-[1.05] tracking-[-0.035em] [overflow-wrap:anywhere] sm:text-[44px]">
        {party.name}
      </h1>
      <p className="mt-4 flex items-center gap-2 text-base text-paper">
        <CalendarDays className="size-[18px] text-subtle" aria-hidden />
        <time dateTime={party.party_at}>{formatDateTime(party.party_at)}</time>
      </p>
      {party.accepting_responses && (
        <p className="mt-4 text-base leading-[1.6] text-muted-foreground">
          Tell the host what you eat. It takes about 30 seconds, no sign-up.
          {party.rsvp_deadline && (
            <>
              {" "}
              Reply by{" "}
              <time dateTime={party.rsvp_deadline} className="text-paper">
                {formatDateTime(party.rsvp_deadline)}
              </time>
              .
            </>
          )}
        </p>
      )}
    </section>
  );
}

const NOTICE_TONE = {
  muted: "border-line text-subtle",
  ok: "border-ok/40 text-ok",
  warn: "border-warn/40 text-warn",
  danger: "border-danger/40 text-danger",
} as const;

function Notice({
  icon,
  title,
  text,
  tone = "muted",
  action,
}: {
  icon: React.ReactNode;
  title: string;
  text: string;
  tone?: keyof typeof NOTICE_TONE;
  action?: React.ReactNode;
}) {
  return (
    <section
      role="status"
      className="flex flex-col items-start gap-4 rounded-[18px] border border-line bg-panel p-6 sm:p-8"
    >
      <span
        className={cn("grid size-10 place-items-center rounded-full border", NOTICE_TONE[tone])}
      >
        {icon}
      </span>
      <div className="flex flex-col gap-2">
        <h2 className="text-[24px] leading-[1.15] sm:text-[28px]">{title}</h2>
        <p className="text-base leading-[1.6] text-muted-foreground">{text}</p>
      </div>
      {action}
    </section>
  );
}

function GuestPageSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading the party" className="flex flex-col gap-8">
      <div className="flex flex-col gap-3">
        <div className="h-4 w-28 animate-pulse rounded bg-panel-3" />
        <div className="h-10 w-3/4 animate-pulse rounded-lg bg-panel-3" />
        <div className="h-5 w-48 animate-pulse rounded bg-panel-3" />
      </div>
      <div className="h-96 animate-pulse rounded-[18px] border border-line bg-panel" />
    </div>
  );
}
