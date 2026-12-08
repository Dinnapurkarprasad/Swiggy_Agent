"use client";

import { ArrowLeft, CalendarDays, CircleAlert, Clock, SearchX, Wallet } from "lucide-react";
import * as motion from "motion/react-client";
import Link from "next/link";

import { AgentPanel } from "@/components/host/agent/agent-panel";
import { AuthGate } from "@/components/host/auth-gate";
import { GHOST_BUTTON, SECONDARY_BUTTON } from "@/components/host/buttons";
import { Notice } from "@/components/host/notice";
import { GuestList } from "@/components/host/party/guest-list";
import { ShareCard } from "@/components/host/party/share-card";
import { SummaryPanel } from "@/components/host/party/summary-panel";
import { StatusBadge } from "@/components/host/status-badge";
import { errorMessage } from "@/lib/errors";
import { formatDateTime, formatRelative, formatRupees } from "@/lib/format";
import { useNow } from "@/lib/hooks/use-now";
import { ApiError } from "@/lib/http";
import { useMyParty } from "@/lib/mutations/host";
import type { PartyDetail } from "@/lib/types/party";

const EASE = [0.2, 0.7, 0.2, 1] as const;

// /host/parties/[partyId]: sign in, then everything about one party on one page.
export function HostParty({ partyId }: { partyId: string }) {
  return <AuthGate>{() => <PartyPage partyId={partyId} />}</AuthGate>;
}

function PartyPage({ partyId }: { partyId: string }) {
  const party = useMyParty(partyId);

  if (party.isPending) return <PartySkeleton />;
  if (party.isError) {
    const notFound = party.error instanceof ApiError && party.error.status === 404;
    return (
      <>
        <BackLink />
        <Notice
          icon={
            notFound ? (
              <SearchX className="size-5" aria-hidden />
            ) : (
              <CircleAlert className="size-5" aria-hidden />
            )
          }
          tone={notFound ? "muted" : "danger"}
          title={notFound ? "We couldn't find that party." : "Couldn't load this party."}
          text={
            notFound
              ? "It may have been deleted, or it belongs to another Google account."
              : errorMessage(party.error)
          }
          action={
            notFound ? (
              <Link href="/host" className={SECONDARY_BUTTON}>
                See your parties
              </Link>
            ) : (
              <button type="button" onClick={() => void party.refetch()} className={SECONDARY_BUTTON}>
                Try again
              </button>
            )
          }
        />
      </>
    );
  }

  const p = party.data;
  return (
    <>
      <BackLink />
      <PartyHeader party={p} />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px] lg:items-start">
        <aside className="flex min-w-0 flex-col gap-6 lg:sticky lg:top-24 lg:order-last">
          <ShareCard party={p} />
          <SummaryPanel summary={p.summary} />
        </aside>
        <div className="flex min-w-0 flex-col gap-6">
          <AgentPanel party={p} />
          <GuestList responses={p.responses} />
        </div>
      </div>
    </>
  );
}

function BackLink() {
  return (
    <Link href="/host" className={`${GHOST_BUTTON} -ml-3 -mb-4 self-start`}>
      <ArrowLeft className="size-4" aria-hidden /> All parties
    </Link>
  );
}

function PartyHeader({ party }: { party: PartyDetail }) {
  const now = useNow(60_000);
  const deadlinePassed =
    party.rsvp_deadline !== null && new Date(party.rsvp_deadline).getTime() < now;
  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: EASE }}
      className="flex flex-col gap-4"
    >
      <StatusBadge status={party.status} className="self-start" />
      <h1 className="text-[34px] leading-[1.05] [overflow-wrap:anywhere] sm:text-[46px]">
        {party.name}
      </h1>
      <dl className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted-foreground">
        <div className="flex items-center gap-2">
          <CalendarDays className="size-4 text-subtle" aria-hidden />
          <dt className="sr-only">When</dt>
          <dd>
            <time dateTime={party.party_at}>{formatDateTime(party.party_at)}</time>
            <span className="text-faint"> · {formatRelative(party.party_at, now)}</span>
          </dd>
        </div>
        {party.rsvp_deadline && (
          <div className="flex items-center gap-2">
            <Clock className="size-4 text-subtle" aria-hidden />
            <dt className="sr-only">RSVP deadline</dt>
            <dd>
              {deadlinePassed ? "RSVPs closed " : "RSVPs close "}
              <time dateTime={party.rsvp_deadline}>{formatDateTime(party.rsvp_deadline)}</time>
            </dd>
          </div>
        )}
        {party.budget_per_person_paise !== null && (
          <div className="flex items-center gap-2">
            <Wallet className="size-4 text-subtle" aria-hidden />
            <dt className="sr-only">Budget</dt>
            <dd>{formatRupees(party.budget_per_person_paise)} per person</dd>
          </div>
        )}
      </dl>
    </motion.section>
  );
}

function PartySkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading party" className="flex flex-col gap-6">
      <div className="h-6 w-28 animate-pulse rounded-full bg-panel-3" />
      <div className="h-12 w-2/3 animate-pulse rounded-lg bg-panel-3" />
      <div className="h-4 w-1/2 animate-pulse rounded bg-panel-3" />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="h-72 animate-pulse rounded-[18px] border border-line bg-panel" />
        <div className="h-56 animate-pulse rounded-[18px] border border-line bg-panel" />
      </div>
    </div>
  );
}
