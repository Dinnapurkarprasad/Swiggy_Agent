"use client";

import {
  Ban,
  BadgeIndianRupee,
  CircleAlert,
  LoaderCircle,
  MapPin,
  ShieldCheck,
  Sparkles,
  TicketPercent,
  TriangleAlert,
} from "lucide-react";
import { useState } from "react";

import { PRIMARY_BUTTON, SECONDARY_BUTTON } from "@/components/host/buttons";
import { InlineError } from "@/components/host/notice";
import { errorMessage } from "@/lib/errors";
import { useAddresses, useGeneratePlans } from "@/lib/mutations/agent";
import type { AgentRun } from "@/lib/types/agent";
import type { PartyDetail } from "@/lib/types/party";
import { cn } from "@/lib/utils";

// Before the agent runs (or after a run that ended without orders): pick the address, start.
export function AgentStart({
  party,
  lastRun,
  onStarted,
}: {
  party: PartyDetail;
  lastRun: AgentRun | null;
  onStarted: () => void;
}) {
  const hasAnswers = party.responses.length > 0;
  const generate = useGeneratePlans(party.id);
  const addresses = useAddresses(hasAnswers);
  const [picked, setPicked] = useState<string | null>(null);
  const addressId = picked ?? addresses.data?.default_address_id ?? addresses.data?.addresses[0]?.id ?? null;

  if (party.status === "done") {
    return (
      <Outcome
        tone="ok"
        icon={<ShieldCheck className="size-5" aria-hidden />}
        title="The food for this party is ordered."
        text="Track the orders in your Swiggy app."
      />
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {lastRun && <LastRunOutcome run={lastRun} />}

      <div className="flex flex-col gap-2">
        <h3 className="text-[24px] leading-tight sm:text-[28px]">
          {lastRun ? "Run the agent again" : "Let the agent plan the food"}
        </h3>
        <p className="text-[15px] leading-[1.6] text-muted-foreground">
          {hasAnswers
            ? `It reads ${party.responses.length} ${party.responses.length === 1 ? "answer" : "answers"}, searches Swiggy and drafts up to three plans that cover every diet and allergy. Nothing is ordered until you approve a plan.`
            : "Once a guest answers, the agent can read the answers, search Swiggy and draft plans for you to approve."}
        </p>
      </div>

      <ul className="flex flex-wrap gap-2 text-[13px] text-muted-foreground">
        <Feature icon={<ShieldCheck className="size-3.5 text-ok" aria-hidden />}>Allergy-safe dishes only</Feature>
        <Feature icon={<BadgeIndianRupee className="size-3.5 text-brand" aria-hidden />}>
          Every order ≤ ₹1000
        </Feature>
        <Feature icon={<TicketPercent className="size-3.5 text-brand" aria-hidden />}>Best coupon applied</Feature>
      </ul>

      {hasAnswers && (
        <fieldset className="flex flex-col gap-3">
          <legend className="mb-3 flex items-center gap-2 font-mono text-[12px] text-subtle">
            <MapPin className="size-3.5" aria-hidden /> Deliver to
          </legend>
          {addresses.isPending ? (
            <div className="grid gap-2 sm:grid-cols-2">
              {[0, 1].map((i) => (
                <div key={i} className="h-[72px] animate-pulse rounded-xl border border-line bg-panel-2" />
              ))}
            </div>
          ) : addresses.isError ? (
            <div className="flex flex-wrap items-center gap-3 text-sm text-danger">
              <CircleAlert className="size-4" aria-hidden />
              Couldn&apos;t load your Swiggy addresses. {errorMessage(addresses.error)}
              <button type="button" onClick={() => void addresses.refetch()} className={SECONDARY_BUTTON}>
                Retry
              </button>
            </div>
          ) : addresses.data.addresses.length === 0 ? (
            <p className="text-sm text-warn">
              Your Swiggy account has no saved address. Add one in the Swiggy app, then come back.
            </p>
          ) : (
            <div className="grid gap-2 sm:grid-cols-2">
              {addresses.data.addresses.map((a) => {
                const selected = a.id === addressId;
                return (
                  <label
                    key={a.id}
                    className={cn(
                      "flex cursor-pointer items-start gap-3 rounded-xl border p-3.5 transition-colors",
                      selected
                        ? "border-brand bg-brand/10"
                        : "border-line-strong hover:border-subtle",
                    )}
                  >
                    <input
                      type="radio"
                      name="address"
                      value={a.id}
                      checked={selected}
                      onChange={() => setPicked(a.id)}
                      className="mt-1 accent-brand"
                    />
                    <span className="min-w-0">
                      <span className="block font-medium text-paper">{a.label}</span>
                      <span className="block text-[13px] leading-[1.45] text-muted-foreground">{a.line}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          )}
        </fieldset>
      )}

      <div className="flex flex-col gap-3">
        <button
          type="button"
          disabled={!hasAnswers || !addressId || generate.isPending}
          onClick={() => generate.mutate({ address_id: addressId }, { onSuccess: onStarted })}
          className={cn(PRIMARY_BUTTON, "self-start")}
        >
          {generate.isPending ? (
            <LoaderCircle className="size-4 animate-spin" aria-hidden />
          ) : (
            <Sparkles className="size-4" aria-hidden />
          )}
          {generate.isPending ? "Starting the agent…" : "Generate meal plans"}
        </button>
        {!hasAnswers && (
          <p className="text-[13px] text-subtle">Waiting for the first guest to answer.</p>
        )}
        {generate.isError && <InlineError>{errorMessage(generate.error)}</InlineError>}
      </div>
    </div>
  );
}

function LastRunOutcome({ run }: { run: AgentRun }) {
  if (run.error) {
    return (
      <Outcome
        tone="danger"
        icon={<CircleAlert className="size-5" aria-hidden />}
        title="The agent stopped unexpectedly."
        text={run.error}
      />
    );
  }
  if (run.status === "cancelled") {
    return (
      <Outcome
        tone="muted"
        icon={<Ban className="size-5" aria-hidden />}
        title="You cancelled the last plans."
        text="Nothing was ordered. Start again whenever you're ready."
      />
    );
  }
  if (run.message) {
    return (
      <Outcome
        tone="warn"
        icon={<TriangleAlert className="size-5" aria-hidden />}
        title="The last run stopped before making plans."
        text={run.message}
      />
    );
  }
  return null;
}

function Outcome({
  tone,
  icon,
  title,
  text,
}: {
  tone: "ok" | "warn" | "danger" | "muted";
  icon: React.ReactNode;
  title: string;
  text: string;
}) {
  return (
    <div
      role="status"
      className={cn(
        "flex items-start gap-3 rounded-xl border p-4",
        tone === "ok" && "border-ok/40 bg-ok/5 text-ok",
        tone === "warn" && "border-warn/40 bg-warn/5 text-warn",
        tone === "danger" && "border-danger/40 bg-danger/10 text-danger",
        tone === "muted" && "border-line text-subtle",
      )}
    >
      <span className="mt-0.5 flex-none">{icon}</span>
      <div className="flex flex-col gap-1">
        <p className="font-medium">{title}</p>
        <p className="text-sm leading-[1.55] text-muted-foreground">{text}</p>
      </div>
    </div>
  );
}

function Feature({ icon, children }: { icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <li className="inline-flex items-center gap-1.5 rounded-full border border-line px-3 py-1.5">
      {icon}
      {children}
    </li>
  );
}
