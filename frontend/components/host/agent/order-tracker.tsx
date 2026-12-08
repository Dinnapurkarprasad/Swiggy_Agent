"use client";

import {
  Bike,
  ChefHat,
  CircleAlert,
  CircleCheck,
  CircleDashed,
  LoaderCircle,
  PackageCheck,
  PartyPopper,
  ReceiptText,
  Store,
  TriangleAlert,
} from "lucide-react";
import { motion, useReducedMotion } from "motion/react";

import { formatRupees, listNames, withGuestNames } from "@/lib/format";
import type { AgentRun, OrderResult, PlannedOrder, TrackingUpdate } from "@/lib/types/agent";
import { cn } from "@/lib/utils";

const EASE = [0.2, 0.7, 0.2, 1] as const;

// Swiggy's order statuses in delivery order (the mock walks the same path).
const DELIVERY_STEPS = [
  { status: "CONFIRMED", label: "Confirmed", icon: ReceiptText },
  { status: "PREPARING", label: "Cooking", icon: ChefHat },
  { status: "OUT_FOR_DELIVERY", label: "On the way", icon: Bike },
  { status: "DELIVERED", label: "Delivered", icon: PackageCheck },
] as const;

// After approval: each order's outcome, then live delivery status until everything arrives.
export function OrderTracker({ run, mock }: { partyId: string; run: AgentRun; mock: boolean }) {
  const names = Object.fromEntries(run.guests.map((g) => [g.id, g.name]));
  const planned = run.approved_plan?.orders ?? [];
  const placed = run.orders.filter((o) => o.outcome === "placed");
  const paid = placed.reduce((n, o) => n + (o.to_pay_paise ?? 0), 0);

  return (
    <div className="flex flex-col gap-6">
      <TrackerHeader run={run} placed={placed.length} total={planned.length} mock={mock} />

      {(run.status === "partial_failure" || run.status === "order_failed") && run.message && (
        <div
          role="alert"
          className="flex flex-col gap-2 rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm"
        >
          <p className="flex items-start gap-2 font-medium text-danger">
            <CircleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
            {withGuestNames(run.message, names)}
          </p>
          <p className="pl-6 text-muted-foreground">
            Nothing was re-planned or re-ordered on its own. Order for them yourself in the Swiggy
            app, or start a new party for just these guests.
          </p>
        </div>
      )}
      {run.status === "tracking_stopped" && run.message && (
        <p className="flex items-start gap-2 rounded-xl border border-warn/40 bg-warn/5 px-4 py-3 text-sm text-warn">
          <TriangleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
          {run.message}
        </p>
      )}
      {run.error && (
        <p className="flex items-start gap-2 rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
          <CircleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
          {run.error} Check your Swiggy app before ordering anything again.
        </p>
      )}

      <ol className="flex flex-col gap-3">
        {planned.map((order, i) => {
          const result = run.orders.find((r) => r.index === i);
          const tracking = result?.swiggy_order_id
            ? run.tracking.find((t) => t.order_id === result.swiggy_order_id)
            : undefined;
          return (
            <motion.li
              key={`${order.restaurant_id}-${i}`}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: i * 0.06, ease: EASE }}
            >
              <TrackedOrder
                order={order}
                index={i}
                result={result}
                tracking={tracking}
                placing={!result && run.running}
                names={names}
              />
            </motion.li>
          );
        })}
      </ol>

      {placed.length > 0 && (
        <p className="flex items-center justify-between border-t border-line pt-4 text-sm text-muted-foreground">
          <span>
            {placed.length} {placed.length === 1 ? "order" : "orders"} placed · cash on delivery
          </span>
          <span className="font-heading text-[20px] font-semibold text-paper">{formatRupees(paid)}</span>
        </p>
      )}
    </div>
  );
}

function TrackerHeader({
  run,
  placed,
  total,
  mock,
}: {
  run: AgentRun;
  placed: number;
  total: number;
  mock: boolean;
}) {
  const reduce = useReducedMotion();
  const s = run.status;
  const head =
    s === "delivered"
      ? { icon: PartyPopper, tone: "text-ok", kicker: "all delivered", title: "Food's here. Enjoy the party!" }
      : s === "ordered" || (s === "ordering" && placed === total && total > 0)
        ? { icon: Bike, tone: "text-brand", kicker: "tracking live", title: "Orders placed. Tracking delivery." }
        : s === "partial_failure"
          ? { icon: TriangleAlert, tone: "text-danger", kicker: "needs you", title: `${placed} of ${total} orders went through` }
          : s === "order_failed"
            ? { icon: CircleAlert, tone: "text-danger", kicker: "needs you", title: "The order didn't go through" }
            : s === "tracking_stopped"
              ? { icon: CircleCheck, tone: "text-ok", kicker: "placed", title: "Orders placed. Tracking stopped." }
              : { icon: LoaderCircle, tone: "text-brand", kicker: "ordering", title: "Placing your orders" };
  const Icon = head.icon;
  const spinning = Icon === LoaderCircle;

  return (
    <div className="flex items-start gap-4">
      <motion.span
        initial={reduce ? false : { scale: 0.5, opacity: 0, rotate: -12 }}
        animate={{ scale: 1, opacity: 1, rotate: 0 }}
        transition={{ type: "spring", stiffness: 320, damping: 18 }}
        className={cn("grid size-12 flex-none place-items-center rounded-2xl border border-line bg-ink", head.tone)}
      >
        <Icon className={cn("size-6", spinning && "animate-spin")} aria-hidden />
      </motion.span>
      <div>
        <p className={cn("font-mono text-[12px]", head.tone)}>
          {head.kicker}
          {mock && <span className="text-faint"> · simulated</span>}
        </p>
        <h3 className="mt-1 text-[24px] leading-tight sm:text-[28px]">{head.title}</h3>
        {run.approved_plan && (
          <p className="mt-1 text-sm text-muted-foreground">
            {run.approved_plan.label} · {total} {total === 1 ? "order" : "orders"}
          </p>
        )}
      </div>
    </div>
  );
}

function TrackedOrder({
  order,
  index,
  result,
  tracking,
  placing,
  names,
}: {
  order: PlannedOrder;
  index: number;
  result: OrderResult | undefined;
  tracking: TrackingUpdate | undefined;
  placing: boolean;
  names: Record<string, string>;
}) {
  const items = order.items.map((i) => `${i.qty}× ${i.name}`).join(", ");
  const who = result?.for_guests.length
    ? result.for_guests.map((g) => names[g] ?? g)
    : [...new Set(order.items.flatMap((i) => i.for_guests))].map((g) => names[g] ?? g);

  return (
    <article
      className={cn(
        "flex flex-col gap-4 rounded-2xl border bg-ink p-4 sm:p-5",
        result?.outcome === "failed" || result?.outcome === "uncertain"
          ? "border-danger/40"
          : "border-line",
      )}
    >
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-mono text-[12px] text-subtle">
            order {index + 1}
            {result?.swiggy_order_id && <> · #{result.swiggy_order_id}</>}
          </p>
          <h4 className="mt-1 flex items-center gap-2 text-[17px] font-semibold [overflow-wrap:anywhere]">
            <Store className="size-4 flex-none text-brand" aria-hidden />
            {order.restaurant_name}
          </h4>
          <p className="mt-1 text-[13px] text-muted-foreground">{items}</p>
          {who.length > 0 && <p className="text-[13px] text-subtle">for {listNames(who)}</p>}
        </div>
        <span className="font-mono text-[13px] text-paper">
          {formatRupees(result?.to_pay_paise ?? order.to_pay_paise)}
        </span>
      </header>

      <Outcome result={result} tracking={tracking} placing={placing} />
    </article>
  );
}

function Outcome({
  result,
  tracking,
  placing,
}: {
  result: OrderResult | undefined;
  tracking: TrackingUpdate | undefined;
  placing: boolean;
}) {
  if (!result) {
    return (
      <p className="flex items-center gap-2 text-sm text-subtle">
        {placing ? (
          <>
            <LoaderCircle className="size-4 animate-spin text-brand" aria-hidden /> Waiting its turn…
          </>
        ) : (
          <>
            <CircleDashed className="size-4" aria-hidden /> Not placed
          </>
        )}
      </p>
    );
  }
  if (result.outcome === "failed") {
    return (
      <p className="flex items-start gap-2 text-sm text-danger">
        <CircleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
        Not placed: {result.error ?? "Swiggy refused the order."}
      </p>
    );
  }
  if (result.outcome === "uncertain") {
    return (
      <p className="flex items-start gap-2 text-sm text-warn">
        <TriangleAlert className="mt-0.5 size-4 flex-none" aria-hidden />
        Swiggy didn&apos;t confirm this one. Check your Swiggy app before ordering it again.
      </p>
    );
  }
  if (result.outcome === "skipped") {
    return (
      <p className="flex items-center gap-2 text-sm text-subtle">
        <CircleDashed className="size-4" aria-hidden /> Not placed, because an earlier order failed.
      </p>
    );
  }
  return (
    <div className="flex flex-col gap-3">
      <DeliverySteps status={tracking?.status ?? "CONFIRMED"} />
      {tracking && (
        <p className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
          <span className="text-paper">
            {tracking.title}
            <span className="text-subtle"> · {tracking.subtitle}</span>
          </span>
          {tracking.eta_text && (
            <span className="font-mono text-[12px] text-brand">ETA {tracking.eta_text}</span>
          )}
        </p>
      )}
      {result.recovered_after_error && (
        <p className="text-[12px] text-subtle">
          Swiggy reported an error, but the order went through. It was not placed twice.
        </p>
      )}
    </div>
  );
}

function DeliverySteps({ status }: { status: string }) {
  const reduce = useReducedMotion();
  if (status === "CANCELLED") {
    return (
      <p className="flex items-center gap-2 text-sm text-danger">
        <CircleAlert className="size-4" aria-hidden /> Cancelled by Swiggy or the restaurant.
      </p>
    );
  }
  const at = Math.max(
    0,
    DELIVERY_STEPS.findIndex((s) => s.status === status),
  );
  return (
    <ol className="grid grid-cols-4 gap-1.5" aria-label={`Delivery status: ${DELIVERY_STEPS[at].label}`}>
      {DELIVERY_STEPS.map((step, i) => {
        const Icon = step.icon;
        const done = i <= at;
        const current = i === at && status !== "DELIVERED";
        return (
          <li key={step.status} className="flex flex-col gap-1.5">
            <div className="h-1 overflow-hidden rounded-full bg-panel-3">
              <motion.div
                className={cn("h-full", status === "DELIVERED" ? "bg-ok" : "bg-brand")}
                initial={false}
                animate={{ width: done ? "100%" : "0%" }}
                transition={{ duration: reduce ? 0 : 0.6, ease: EASE }}
              />
            </div>
            <span
              className={cn(
                "flex items-center gap-1 text-[11px] sm:text-[12px]",
                done ? "text-paper" : "text-faint",
                current && "text-brand",
              )}
            >
              <Icon className={cn("size-3.5 flex-none", current && !reduce && "animate-pulse")} aria-hidden />
              <span className="truncate">{step.label}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}
