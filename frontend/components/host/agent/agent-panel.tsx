"use client";

import { Bot, CircleAlert } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";

import { AgentProgress } from "@/components/host/agent/agent-progress";
import { AgentStart } from "@/components/host/agent/agent-start";
import { OrderTracker } from "@/components/host/agent/order-tracker";
import { PlanReview } from "@/components/host/agent/plan-review";
import { SECONDARY_BUTTON } from "@/components/host/buttons";
import { Notice } from "@/components/host/notice";
import { errorMessage } from "@/lib/errors";
import { useAgentRun, useSyncPartyWithRun } from "@/lib/mutations/agent";
import { useHealth } from "@/lib/mutations/health";
import type { AgentRun, AgentStatus } from "@/lib/types/agent";
import type { PartyDetail } from "@/lib/types/party";

// Statuses where the run has reached Swiggy: from here on we show the orders.
const ORDER_STATUSES = new Set<AgentStatus>([
  "ordering",
  "ordered",
  "partial_failure",
  "order_failed",
  "delivered",
  "tracking_stopped",
]);

export type HostIntent = "approve" | "regenerate" | null;
type View = "start" | "progress" | "review" | "orders";

function viewOf(run: AgentRun | null, intent: HostIntent): View {
  if (!run) return "start";
  if (run.awaiting_decision) return "review";
  if (run.status && ORDER_STATUSES.has(run.status)) return "orders";
  // Right after the host answers, the run still says awaiting_approval for a moment.
  if (run.running && run.status === "awaiting_approval") {
    return intent === "approve" ? "orders" : "progress";
  }
  if (run.running) return "progress";
  return "start";
}

// The agent card on the party page: start → live progress → plans to approve → orders.
export function AgentPanel({ party }: { party: PartyDetail }) {
  const run = useAgentRun(party.id);
  useSyncPartyWithRun(party.id, run.data);
  const health = useHealth();
  const [intent, setIntent] = useState<HostIntent>(null);
  const mock = health.data?.swiggy_mode === "mock";

  return (
    <section
      aria-labelledby="agent-title"
      className="rounded-[22px] border border-line bg-panel"
    >
      <header className="flex items-center justify-between gap-3 border-b border-line px-5 py-4 sm:px-7">
        <h2 id="agent-title" className="flex items-center gap-2.5 text-[18px]">
          <span className="grid size-8 place-items-center rounded-lg bg-brand/15 text-brand">
            <Bot className="size-[18px]" aria-hidden />
          </span>
          Party agent
        </h2>
        {health.data && (
          <span
            className={
              mock
                ? "rounded-full border border-warn/40 px-2.5 py-0.5 font-mono text-[11px] text-warn"
                : "rounded-full border border-ok/40 px-2.5 py-0.5 font-mono text-[11px] text-ok"
            }
            title={mock ? "Orders go to a simulated Swiggy. Nothing is charged." : undefined}
          >
            {mock ? "mock swiggy" : `swiggy ${health.data.swiggy_mode}`}
          </span>
        )}
      </header>

      <div className="p-5 sm:p-7">
        {run.isPending ? (
          <div aria-busy="true" aria-label="Loading the agent" className="flex flex-col gap-4">
            <div className="h-6 w-1/2 animate-pulse rounded bg-panel-3" />
            <div className="h-4 w-3/4 animate-pulse rounded bg-panel-3" />
            <div className="h-24 animate-pulse rounded-xl bg-panel-2" />
          </div>
        ) : run.isError ? (
          <Notice
            className="border-0 bg-transparent p-0 sm:p-0"
            icon={<CircleAlert className="size-5" aria-hidden />}
            tone="danger"
            title="Couldn't reach the agent."
            text={errorMessage(run.error)}
            action={
              <button type="button" onClick={() => void run.refetch()} className={SECONDARY_BUTTON}>
                Try again
              </button>
            }
          />
        ) : (
          <AgentView party={party} run={run.data} intent={intent} setIntent={setIntent} mock={mock} />
        )}
      </div>
    </section>
  );
}

function AgentView({
  party,
  run,
  intent,
  setIntent,
  mock,
}: {
  party: PartyDetail;
  run: AgentRun | null;
  intent: HostIntent;
  setIntent: (intent: HostIntent) => void;
  mock: boolean;
}) {
  const view = viewOf(run, intent);
  return (
    <AnimatePresence mode="wait" initial={false}>
      <motion.div
        key={view}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -8 }}
        transition={{ duration: 0.3, ease: [0.2, 0.7, 0.2, 1] }}
      >
        {view === "start" && <AgentStart party={party} lastRun={run} onStarted={() => setIntent(null)} />}
        {view === "progress" && run && <AgentProgress run={run} regenerating={intent === "regenerate"} />}
        {view === "review" && run && (
          <PlanReview partyId={party.id} run={run} mock={mock} onIntent={setIntent} />
        )}
        {view === "orders" && run && <OrderTracker partyId={party.id} run={run} mock={mock} />}
      </motion.div>
    </AnimatePresence>
  );
}
