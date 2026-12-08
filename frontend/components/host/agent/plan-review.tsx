"use client";

import {
  Ban,
  Check,
  ChevronDown,
  CircleCheck,
  Info,
  LoaderCircle,
  RefreshCw,
  ShoppingBag,
  TriangleAlert,
} from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";

import type { HostIntent } from "@/components/host/agent/agent-panel";
import { OrderCard } from "@/components/host/agent/order-card";
import { GHOST_BUTTON, PRIMARY_BUTTON, SECONDARY_BUTTON } from "@/components/host/buttons";
import { InlineError } from "@/components/host/notice";
import { errorMessage } from "@/lib/errors";
import { formatRupees, withGuestNames } from "@/lib/format";
import { useApprovePlan, useCancelPlans, useRegeneratePlans } from "@/lib/mutations/agent";
import type { AgentRun, Plan } from "@/lib/types/agent";
import { cn } from "@/lib/utils";

const EASE = [0.2, 0.7, 0.2, 1] as const;
const FEEDBACK_MAX = 300;
const FEEDBACK_CHIPS = [
  "Make it cheaper",
  "Fewer deliveries",
  "More variety",
  "Less spicy",
  "Add a dessert",
] as const;

type Mode = "idle" | "approve" | "regenerate" | "cancel";

// The host-approval interrupt: compare the plans, then approve one, ask for new ones, or cancel.
export function PlanReview({
  partyId,
  run,
  mock,
  onIntent,
}: {
  partyId: string;
  run: AgentRun;
  mock: boolean;
  onIntent: (intent: HostIntent) => void;
}) {
  const [selected, setSelected] = useState(0);
  const [mode, setMode] = useState<Mode>("idle");
  const names = Object.fromEntries(run.guests.map((g) => [g.id, g.name]));
  const people = run.guests.reduce((n, g) => n + g.headcount, 0);
  const plan = run.plans[Math.min(selected, run.plans.length - 1)];

  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="flex items-center gap-2 font-mono text-[12px] text-ok">
          <CircleCheck className="size-3.5" aria-hidden /> passed every safety check
        </p>
        <h3 className="mt-2 text-[24px] leading-tight sm:text-[28px]">
          {run.plans.length === 1 ? "Here's the plan" : `Pick one of ${run.plans.length} plans`}
        </h3>
        <p className="mt-1.5 text-[15px] text-muted-foreground">
          For {people} {people === 1 ? "person" : "people"}. Everyone has a main they can eat, and no
          order is over ₹1000.
        </p>
      </div>

      {run.message && (
        <p className="flex items-start gap-2 rounded-xl border border-warn/40 bg-warn/5 px-4 py-3 text-sm text-warn">
          <TriangleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
          {run.message}
        </p>
      )}

      {run.plans.length > 1 && (
        <div role="tablist" aria-label="Plans" className="grid gap-2 sm:grid-cols-3">
          {run.plans.map((p, i) => {
            const active = i === selected;
            return (
              <button
                key={`${p.label}-${i}`}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => {
                  setSelected(i);
                  setMode("idle");
                }}
                className={cn(
                  "relative flex flex-col items-start gap-1 rounded-xl border px-4 py-3 text-left transition-colors",
                  active ? "border-brand" : "border-line-strong hover:border-subtle",
                )}
              >
                {active && (
                  <motion.span
                    layoutId="plan-tab"
                    aria-hidden
                    className="absolute inset-0 rounded-xl bg-brand/10"
                    transition={{ type: "spring", stiffness: 420, damping: 34 }}
                  />
                )}
                <span className={cn("relative text-sm font-semibold", active ? "text-brand" : "text-paper")}>
                  {p.label}
                </span>
                <span className="relative font-mono text-[12px] text-muted-foreground">
                  {formatRupees(p.total_paise)} · {p.orders.length}{" "}
                  {p.orders.length === 1 ? "order" : "orders"}
                </span>
              </button>
            );
          })}
        </div>
      )}

      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={selected}
          role="tabpanel"
          initial={{ opacity: 0, x: 12 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -12 }}
          transition={{ duration: 0.25, ease: EASE }}
        >
          <PlanDetails plan={plan} run={run} names={names} />
        </motion.div>
      </AnimatePresence>

      <PlanActions
        partyId={partyId}
        plan={plan}
        planIndex={selected}
        mock={mock}
        mode={mode}
        setMode={setMode}
        onIntent={onIntent}
      />
    </div>
  );
}

function PlanDetails({
  plan,
  run,
  names,
}: {
  plan: Plan;
  run: AgentRun;
  names: Record<string, string>;
}) {
  return (
    <div className="flex flex-col gap-5">
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Figure label="Total" value={formatRupees(plan.total_paise)} strong />
        <Figure
          label="Saved"
          value={plan.savings_paise > 0 ? formatRupees(plan.savings_paise) : "—"}
          tone={plan.savings_paise > 0 ? "ok" : undefined}
        />
        <Figure label="Deliveries" value={String(plan.orders.length)} />
        <Figure label="Per person" value={formatRupees(plan.cost_per_person_paise)} />
      </dl>

      {(plan.warnings.length > 0 || plan.compromises.length > 0) && (
        <ul className="flex flex-col gap-2 text-sm">
          {plan.warnings.map((w) => (
            <li key={w} className="flex items-start gap-2 text-warn">
              <TriangleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
              {withGuestNames(w, names)}
            </li>
          ))}
          {plan.compromises.map((c) => (
            <li key={c} className="flex items-start gap-2 text-muted-foreground">
              <Info className="mt-0.5 size-4 flex-none text-subtle" aria-hidden />
              {withGuestNames(c, names)}
            </li>
          ))}
        </ul>
      )}

      <div className="flex flex-col gap-3">
        {plan.orders.map((order, i) => (
          <motion.div
            key={`${order.restaurant_id}-${i}`}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.05 + i * 0.06, ease: EASE }}
          >
            <OrderCard order={order} index={i} names={names} />
          </motion.div>
        ))}
      </div>

      <details className="group rounded-2xl border border-line">
        <summary className="flex cursor-pointer list-none items-center justify-between gap-2 px-4 py-3 text-sm font-medium text-paper [&::-webkit-details-marker]:hidden">
          Who eats what
          <ChevronDown className="size-4 text-subtle transition-transform group-open:rotate-180" aria-hidden />
        </summary>
        <ul className="grid gap-x-6 gap-y-2.5 border-t border-line px-4 py-3.5 text-sm sm:grid-cols-2">
          {run.guests.map((g) => {
            const dishes = plan.guest_dishes[g.id] ?? [];
            return (
              <li key={g.id} className="flex items-start gap-2">
                {dishes.length > 0 ? (
                  <Check className="mt-0.5 size-4 flex-none text-ok" aria-hidden />
                ) : (
                  <TriangleAlert className="mt-0.5 size-4 flex-none text-warn" aria-hidden />
                )}
                <span className="min-w-0">
                  <span className="font-medium text-paper">
                    {g.name}
                    {g.headcount > 1 && <span className="text-subtle"> ×{g.headcount}</span>}
                  </span>
                  <span className="block text-[13px] text-muted-foreground">
                    {dishes.length > 0 ? dishes.join(", ") : "No dish picked"}
                  </span>
                </span>
              </li>
            );
          })}
        </ul>
      </details>
    </div>
  );
}

function Figure({
  label,
  value,
  strong,
  tone,
}: {
  label: string;
  value: string;
  strong?: boolean;
  tone?: "ok";
}) {
  return (
    <div className="rounded-xl border border-line bg-ink px-3.5 py-3">
      <dt className="font-mono text-[11px] text-subtle">{label}</dt>
      <dd
        className={cn(
          "mt-1 font-heading font-semibold leading-none",
          strong ? "text-[24px] text-paper" : "text-[19px] text-paper",
          tone === "ok" && "text-ok",
        )}
      >
        {value}
      </dd>
    </div>
  );
}

function PlanActions({
  partyId,
  plan,
  planIndex,
  mock,
  mode,
  setMode,
  onIntent,
}: {
  partyId: string;
  plan: Plan;
  planIndex: number;
  mock: boolean;
  mode: Mode;
  setMode: (mode: Mode) => void;
  onIntent: (intent: HostIntent) => void;
}) {
  const approve = useApprovePlan(partyId);
  const regenerate = useRegeneratePlans(partyId);
  const cancel = useCancelPlans(partyId);
  const [feedback, setFeedback] = useState("");
  const busy = approve.isPending || regenerate.isPending || cancel.isPending;
  const error = approve.error ?? regenerate.error ?? cancel.error;
  const orders = plan.orders.length;

  function addChip(chip: string) {
    setFeedback((f) => (f.trim() ? `${f.trim().replace(/[.,]$/, "")}, ${chip.toLowerCase()}` : chip).slice(0, FEEDBACK_MAX));
  }

  return (
    <div className="sticky bottom-3 z-10 flex flex-col gap-3 rounded-2xl border border-line-strong bg-panel-2/95 p-4 shadow-2xl shadow-ink/60 backdrop-blur sm:p-5">
      <AnimatePresence mode="wait" initial={false}>
        {mode === "idle" && (
          <motion.div
            key="idle"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="flex flex-wrap items-center gap-2"
          >
            <button type="button" onClick={() => setMode("approve")} className={PRIMARY_BUTTON}>
              <ShoppingBag className="size-4" aria-hidden /> Approve {plan.label}
            </button>
            <button type="button" onClick={() => setMode("regenerate")} className={SECONDARY_BUTTON}>
              <RefreshCw className="size-4" aria-hidden /> New plans
            </button>
            <button type="button" onClick={() => setMode("cancel")} className={cn(GHOST_BUTTON, "sm:ml-auto")}>
              <Ban className="size-4" aria-hidden /> Cancel
            </button>
          </motion.div>
        )}

        {mode === "approve" && (
          <motion.div key="approve" {...PANEL} className="flex flex-col gap-3">
            <p className="text-[15px] leading-[1.55] text-paper">
              Place {orders} {orders === 1 ? "order" : "orders"} for{" "}
              <span className="font-semibold">{formatRupees(plan.total_paise)}</span>
              {mock ? " on the simulated Swiggy? Nothing is charged." : " on Swiggy, cash on delivery?"}
            </p>
            <p className="text-[13px] text-subtle">
              Orders go out one restaurant at a time. If a live price comes in higher than this plan,
              the agent stops instead of paying more.
            </p>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  approve.mutate(planIndex, { onSuccess: () => onIntent("approve") })
                }
                className={PRIMARY_BUTTON}
              >
                {approve.isPending ? (
                  <LoaderCircle className="size-4 animate-spin" aria-hidden />
                ) : (
                  <Check className="size-4" aria-hidden />
                )}
                {approve.isPending ? "Placing…" : `Yes, place ${orders === 1 ? "it" : "them"}`}
              </button>
              <button type="button" disabled={busy} onClick={() => setMode("idle")} className={SECONDARY_BUTTON}>
                Back
              </button>
            </div>
          </motion.div>
        )}

        {mode === "regenerate" && (
          <motion.form
            key="regenerate"
            {...PANEL}
            className="flex flex-col gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              regenerate.mutate(feedback.trim() || null, { onSuccess: () => onIntent("regenerate") });
            }}
          >
            <label htmlFor="plan-feedback" className="text-[15px] text-paper">
              What should change? <span className="text-subtle">(optional)</span>
            </label>
            <div className="flex flex-wrap gap-1.5">
              {FEEDBACK_CHIPS.map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => addChip(chip)}
                  className="rounded-full border border-line-strong px-3 py-1.5 text-[13px] text-muted-foreground transition-colors hover:border-brand hover:text-brand"
                >
                  {chip}
                </button>
              ))}
            </div>
            <textarea
              id="plan-feedback"
              value={feedback}
              onChange={(e) => setFeedback(e.target.value.slice(0, FEEDBACK_MAX))}
              rows={2}
              placeholder="e.g. Skip pizza, Riya wants biryani"
              className="w-full resize-none rounded-xl border border-line-strong bg-panel px-4 py-3 text-base text-paper outline-none placeholder:text-faint focus-visible:border-brand"
            />
            <div className="flex flex-wrap items-center gap-2">
              <button type="submit" disabled={busy} className={PRIMARY_BUTTON}>
                {regenerate.isPending ? (
                  <LoaderCircle className="size-4 animate-spin" aria-hidden />
                ) : (
                  <RefreshCw className="size-4" aria-hidden />
                )}
                Make new plans
              </button>
              <button type="button" disabled={busy} onClick={() => setMode("idle")} className={SECONDARY_BUTTON}>
                Back
              </button>
              <span className="ml-auto font-mono text-[11px] text-faint">
                {feedback.length}/{FEEDBACK_MAX}
              </span>
            </div>
          </motion.form>
        )}

        {mode === "cancel" && (
          <motion.div key="cancel" {...PANEL} className="flex flex-col gap-3">
            <p className="text-[15px] text-paper">Drop these plans? Nothing has been ordered.</p>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => cancel.mutate(undefined)}
                className={cn(SECONDARY_BUTTON, "border-danger/50 text-danger hover:border-danger")}
              >
                {cancel.isPending ? (
                  <LoaderCircle className="size-4 animate-spin" aria-hidden />
                ) : (
                  <Ban className="size-4" aria-hidden />
                )}
                Drop the plans
              </button>
              <button type="button" disabled={busy} onClick={() => setMode("idle")} className={SECONDARY_BUTTON}>
                Keep them
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
      {error && <InlineError>{errorMessage(error)}</InlineError>}
    </div>
  );
}

const PANEL = {
  initial: { opacity: 0, y: 6 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -6 },
  transition: { duration: 0.2, ease: EASE },
} as const;
