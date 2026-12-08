"use client";

import { ArrowUpRight, CalendarDays, CircleAlert, PartyPopper, Plus, Users, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { AuthGate } from "@/components/host/auth-gate";
import { PRIMARY_BUTTON, SECONDARY_BUTTON } from "@/components/host/buttons";
import { CreatePartyForm } from "@/components/host/create-party-form";
import { Notice } from "@/components/host/notice";
import { StatusBadge } from "@/components/host/status-badge";
import { errorMessage } from "@/lib/errors";
import { formatDateTime, formatRelative } from "@/lib/format";
import { useNow } from "@/lib/hooks/use-now";
import { useMyParties } from "@/lib/mutations/host";
import type { User } from "@/lib/types/auth";
import type { PartyListItem } from "@/lib/types/party";

const EASE = [0.2, 0.7, 0.2, 1] as const;

// /host: sign in, then the host's parties. (A client component, because AuthGate takes a
// render function, and functions can't be passed from a server page.)
export function HostHome() {
  return <AuthGate>{(user) => <PartiesPage user={user} />}</AuthGate>;
}

// The signed-in host's parties and the "new party" form.
function PartiesPage({ user }: { user: User }) {
  const parties = useMyParties();
  const router = useRouter();
  const [creating, setCreating] = useState(false);
  const firstName = (user.name ?? "").split(" ")[0];
  const hasParties = (parties.data?.length ?? 0) > 0;

  return (
    <>
      <section className="flex flex-wrap items-end justify-between gap-5">
        <div>
          <p className="font-mono text-[13px] text-brand">
            {firstName ? `// hi ${firstName.toLowerCase()}` : "// your parties"}
          </p>
          <h1 className="mt-2.5 text-[34px] leading-[1.05] sm:text-[44px]">Your parties</h1>
        </div>
        {!creating && hasParties && (
          <button type="button" onClick={() => setCreating(true)} className={PRIMARY_BUTTON}>
            <Plus className="size-4" aria-hidden /> New party
          </button>
        )}
      </section>

      <AnimatePresence initial={false}>
        {(creating || (parties.isSuccess && !hasParties)) && (
          <motion.section
            key="create"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.35, ease: EASE }}
            className="overflow-hidden"
          >
            <div className="rounded-[18px] border border-line bg-panel p-5 sm:p-7">
              <div className="mb-6 flex items-start justify-between gap-4">
                <div>
                  <h2 className="text-[24px]">
                    {hasParties ? "New party" : "Start your first party"}
                  </h2>
                  <p className="mt-1 text-sm text-muted-foreground">
                    You&apos;ll get a link to share with guests right after.
                  </p>
                </div>
                {hasParties && (
                  <button
                    type="button"
                    onClick={() => setCreating(false)}
                    aria-label="Close"
                    className="grid size-9 place-items-center rounded-lg text-subtle hover:bg-panel-2 hover:text-paper"
                  >
                    <X className="size-4" aria-hidden />
                  </button>
                )}
              </div>
              <CreatePartyForm
                onCreated={(party) => router.push(`/host/parties/${party.id}`)}
                onCancel={hasParties ? () => setCreating(false) : undefined}
              />
            </div>
          </motion.section>
        )}
      </AnimatePresence>

      {parties.isPending ? (
        <ListSkeleton />
      ) : parties.isError ? (
        <Notice
          icon={<CircleAlert className="size-5" aria-hidden />}
          tone="danger"
          title="Couldn't load your parties."
          text={errorMessage(parties.error)}
          action={
            <button type="button" onClick={() => void parties.refetch()} className={SECONDARY_BUTTON}>
              Try again
            </button>
          }
        />
      ) : hasParties ? (
        <ul className="grid gap-4 sm:grid-cols-2">
          {parties.data.map((party, i) => (
            <motion.li
              key={party.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: Math.min(i, 8) * 0.05, ease: EASE }}
            >
              <PartyCard party={party} />
            </motion.li>
          ))}
        </ul>
      ) : null}
    </>
  );
}

function PartyCard({ party }: { party: PartyListItem }) {
  const now = useNow(60_000);
  const past = new Date(party.party_at).getTime() < now;
  return (
    <Link
      href={`/host/parties/${party.id}`}
      className="group flex h-full flex-col gap-5 rounded-[18px] border border-line bg-panel p-5 transition-colors hover:border-line-strong hover:bg-panel-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/60 sm:p-6"
    >
      <div className="flex items-start justify-between gap-3">
        <StatusBadge status={party.status} />
        <ArrowUpRight
          className="size-5 text-subtle transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-brand"
          aria-hidden
        />
      </div>
      <div>
        <h3 className="text-[22px] leading-tight [overflow-wrap:anywhere]">{party.name}</h3>
        <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground">
          <CalendarDays className="size-4 text-subtle" aria-hidden />
          <time dateTime={party.party_at}>{formatDateTime(party.party_at)}</time>
          <span className="text-faint">· {past ? "past" : formatRelative(party.party_at, now)}</span>
        </p>
      </div>
      <div className="mt-auto flex items-center gap-2 border-t border-line pt-4 text-sm">
        {party.response_count > 0 ? (
          <Users className="size-4 text-ok" aria-hidden />
        ) : (
          <PartyPopper className="size-4 text-subtle" aria-hidden />
        )}
        <span className={party.response_count > 0 ? "text-paper" : "text-subtle"}>
          {party.response_count === 0
            ? "No answers yet. Share the link."
            : `${party.response_count} ${party.response_count === 1 ? "guest has" : "guests have"} answered`}
        </span>
      </div>
    </Link>
  );
}

function ListSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading your parties" className="grid gap-4 sm:grid-cols-2">
      {[0, 1].map((i) => (
        <div key={i} className="flex h-48 flex-col gap-4 rounded-[18px] border border-line bg-panel p-6">
          <div className="h-6 w-32 animate-pulse rounded-full bg-panel-3" />
          <div className="h-7 w-3/4 animate-pulse rounded bg-panel-3" />
          <div className="mt-auto h-4 w-1/2 animate-pulse rounded bg-panel-3" />
        </div>
      ))}
    </div>
  );
}
