"use client";

// The four mini-screens of "How it works". Each plays once when it mounts (driven by
// useTicker) and holds its final state. Names, dishes and prices are illustrative.
import { Check, Link as LinkIcon, Loader2, MapPin } from "lucide-react";
import { motion } from "motion/react";

import { GUEST_TONE_CLASS } from "@/components/landing/guest-marquee";
import { POP, RISE } from "@/components/landing/motion-presets";
import { useTicker } from "@/lib/hooks/use-ticker";
import { cn } from "@/lib/utils";

export function StepVisual({ index }: { index: number }) {
  switch (index) {
    case 0:
      return <CreatePartyVisual />;
    case 1:
      return <GuestsVisual />;
    case 2:
      return <AgentVisual />;
    default:
      return <ApproveVisual />;
  }
}

/* ── 01 · you: the create-party form fills itself in ─────────────────────────────────── */

const PARTY_NAME = "Saturday dinner";
const TYPE_MS = 70;

function CreatePartyVisual() {
  const chars = useTicker(PARTY_NAME.length, TYPE_MS, 250);
  // Starts once the name has finished typing.
  const step = useTicker(5, 550, 250 + PARTY_NAME.length * TYPE_MS + 150);

  return (
    <div className="flex h-full flex-col gap-2.5">
      <Field label="Party name">
        {PARTY_NAME.slice(0, chars)}
        {chars < PARTY_NAME.length && (
          <span aria-hidden className="inline-block h-4 w-px animate-pulse bg-brand" />
        )}
      </Field>
      {step >= 1 && (
        <motion.div {...RISE}>
          <Field label="When">Sat, 5 Dec · 8:00 PM</Field>
        </motion.div>
      )}
      {step >= 2 && (
        <motion.div {...RISE}>
          <Field label="Deliver to">
            <MapPin className="size-3.5 text-brand" aria-hidden />
            Home · Koramangala
            <span className="font-mono text-[10px] text-subtle">saved on Swiggy</span>
          </Field>
        </motion.div>
      )}
      {step >= 3 && (
        <motion.div {...RISE}>
          <Field label="Budget per head (optional)">₹300</Field>
        </motion.div>
      )}
      {step >= 4 && (
        <motion.div
          {...POP}
          className="mt-auto flex items-center justify-between gap-3 rounded-xl bg-paper px-3.5 py-3 text-ink"
        >
          <span className="flex min-w-0 items-center gap-2 font-mono text-xs">
            <LinkIcon className="size-3.5 flex-none text-brand" aria-hidden />
            <span className="truncate">dawat.app/p/saturday</span>
          </span>
          <span
            className={cn(
              "inline-flex flex-none items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold text-paper transition-colors duration-300",
              step >= 5 ? "bg-ok-light" : "bg-ink",
            )}
          >
            {step >= 5 ? (
              <>
                <Check className="size-3.5" aria-hidden />
                Copied
              </>
            ) : (
              "Copy link"
            )}
          </span>
        </motion.div>
      )}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-panel-2 px-3.5 py-2.5">
      <div className="font-mono text-[10px] text-subtle">{label}</div>
      <div className="mt-0.5 flex min-h-5 items-center gap-1.5 text-sm text-paper">{children}</div>
    </div>
  );
}

/* ── 02 · guests: responses arrive one by one ─────────────────────────────────────────── */

const GUESTS = [
  { name: "Riya", tags: [{ label: "non-veg", tone: "muted" }, { label: "extra spicy", tone: "muted" }], seconds: 18 },
  { name: "Kabir", tags: [{ label: "non-veg", tone: "muted" }, { label: "loves biryani", tone: "muted" }], seconds: 12 },
  { name: "Sana", tags: [{ label: "dairy-free", tone: "danger" }], seconds: 26 },
  { name: "Aman", tags: [{ label: "very hungry", tone: "warn" }], seconds: 9 },
  { name: "Meera", tags: [{ label: "Jain", tone: "warn" }, { label: "mild", tone: "muted" }], seconds: 21 },
  { name: "Dev", tags: [{ label: "vegan", tone: "ok" }], seconds: 15 },
] as const;

function GuestsVisual() {
  const count = useTicker(GUESTS.length, 600, 250);
  const done = count === GUESTS.length;

  return (
    <div className="flex h-full flex-col gap-3">
      <div className="flex items-center justify-between font-mono text-[11px]">
        <span className="text-subtle">responses</span>
        <span className={done ? "text-ok" : "text-paper"}>
          {count} / {GUESTS.length}
        </span>
      </div>
      <div className="h-1 overflow-hidden rounded bg-line">
        <motion.div
          className="h-1 rounded bg-brand"
          initial={false}
          animate={{ width: `${(count / GUESTS.length) * 100}%` }}
          transition={{ duration: 0.4, ease: "easeOut" }}
        />
      </div>
      <ul className="flex flex-col gap-1.5">
        {GUESTS.slice(0, count).map((g) => (
          <motion.li
            key={g.name}
            {...POP}
            className="flex items-center gap-2.5 rounded-xl border border-line bg-panel-2 px-3 py-1.5"
          >
            <span className="grid size-7 flex-none place-items-center rounded-full bg-panel-3 font-heading text-xs font-bold">
              {g.name[0]}
            </span>
            <span className="text-sm font-semibold">{g.name}</span>
            <span className="flex min-w-0 flex-1 flex-wrap gap-1">
              {g.tags.map((t) => (
                <span
                  key={t.label}
                  className={cn(
                    "rounded-md border border-line px-1.5 py-0.5 font-mono text-[10px]",
                    GUEST_TONE_CLASS[t.tone],
                  )}
                >
                  {t.label}
                </span>
              ))}
            </span>
            <span className="flex-none font-mono text-[10px] text-faint">{g.seconds}s</span>
          </motion.li>
        ))}
      </ul>
      {done && (
        <motion.p {...RISE} className="mt-auto font-mono text-[11px] text-ok">
          everyone answered · avg 17s · no logins
        </motion.p>
      )}
    </div>
  );
}

/* ── 03 · agent: the LangGraph run, node by node ──────────────────────────────────────── */

const RUN = [
  { node: "aggregate_responses", result: "6 guests · 1 Jain · 1 dairy-free · 1 vegan" },
  { node: "search_restaurants", result: "14 open near Koramangala" },
  { node: "fetch_menus_and_coupons", result: "312 dishes · 3 coupons" },
  { node: "generate_plans", result: "3 draft plans" },
  { node: "validate_plans", result: "0 allergen conflicts · every cart ≤ ₹1000" },
] as const;

const PLANS = [
  { name: "Budget", total: "₹1,380", pick: false },
  { name: "Balanced", total: "₹1,530", pick: true },
  { name: "Max variety", total: "₹1,880", pick: false },
] as const;

function AgentVisual() {
  // step = index of the node currently running; RUN.length = all done; +1 = plans shown.
  const step = useTicker(RUN.length + 1, 750, 200);

  return (
    <div className="flex h-full flex-col gap-3 font-mono text-xs">
      <div className="text-faint">$ dawat agent run · saturday-dinner</div>
      <ul className="flex flex-col gap-2.5">
        {RUN.slice(0, Math.min(step + 1, RUN.length)).map((line, i) => {
          const finished = step > i;
          return (
            <motion.li key={line.node} {...RISE} className="flex gap-2.5">
              <span className="mt-px grid size-4 flex-none place-items-center">
                {finished ? (
                  <Check className="size-3.5 text-brand" aria-label="done" />
                ) : (
                  <Loader2
                    className="size-3.5 animate-spin text-subtle motion-reduce:animate-none"
                    aria-label="running"
                  />
                )}
              </span>
              <span className="min-w-0">
                <span className={finished ? "text-paper" : "text-muted-foreground"}>
                  {line.node}
                </span>
                {finished && (
                  <motion.span {...RISE} className="block text-[11px] text-subtle">
                    {line.result}
                  </motion.span>
                )}
              </span>
            </motion.li>
          );
        })}
      </ul>
      {step > RUN.length && (
        <motion.div {...RISE} className="mt-auto grid grid-cols-3 gap-2 font-sans">
          {PLANS.map((p) => (
            <div
              key={p.name}
              className={cn(
                "rounded-xl border px-2.5 py-2",
                p.pick ? "border-brand bg-panel-2" : "border-line",
              )}
            >
              <div className="text-[11px] text-subtle">{p.name}</div>
              <div className="font-heading text-base font-semibold">{p.total}</div>
              {p.pick && <div className="font-mono text-[9.5px] text-brand">recommended</div>}
            </div>
          ))}
        </motion.div>
      )}
    </div>
  );
}

/* ── 04 · you: approve, then the orders move ──────────────────────────────────────────── */

const ORDERS = [
  { restaurant: "Dosa Corner", items: "2 Jain dosa · idli (dairy-free)", total: "₹640", eta: "32 min" },
  { restaurant: "Biryani Point", items: "3 chicken biryani", total: "₹890", eta: "38 min" },
] as const;
const STATUSES = ["Placed", "Preparing", "On the way"] as const;

function ApproveVisual() {
  // 0 waiting · 1 approved · 2+ orders appear and advance (the second one lags by a tick).
  const step = useTicker(5, 900, 500);
  const approved = step >= 1;

  return (
    <div className="flex h-full flex-col gap-3">
      <div className="flex items-baseline justify-between gap-2">
        <span className="font-heading text-base font-semibold tracking-[-0.02em]">
          Balanced plan
        </span>
        <span className="font-mono text-[10px] text-subtle">2 orders · each under ₹1000</span>
      </div>

      <motion.div
        animate={approved ? { scale: [1, 0.96, 1] } : undefined}
        transition={{ duration: 0.3 }}
        className={cn(
          "flex min-h-12 items-center justify-center gap-2 rounded-xl text-sm font-semibold text-ink transition-colors duration-500",
          approved ? "bg-ok" : "bg-brand",
        )}
      >
        {approved ? (
          <>
            <Check className="size-4" aria-hidden />
            Approved · placing 2 orders
          </>
        ) : (
          "Approve Balanced plan · ₹1,530"
        )}
      </motion.div>

      {step >= 2 &&
        ORDERS.map((o, i) => {
          const status = Math.min(STATUSES.length - 1, Math.max(0, step - 2 - i));
          return (
            <motion.div
              key={o.restaurant}
              {...POP}
              className="rounded-xl border border-line bg-panel-2 p-3"
            >
              <div className="flex items-baseline justify-between gap-2">
                <span className="text-sm font-semibold">{o.restaurant}</span>
                <span className="font-mono text-[11px] text-subtle">{o.total}</span>
              </div>
              <div className="mt-0.5 text-xs text-muted-foreground">{o.items}</div>
              <div className="mt-2.5 grid grid-cols-3 gap-1">
                {STATUSES.map((s, k) => (
                  <span
                    key={s}
                    className={cn(
                      "h-1 rounded transition-colors duration-500",
                      k <= status ? "bg-brand" : "bg-line",
                    )}
                  />
                ))}
              </div>
              <div className="mt-1.5 flex justify-between font-mono text-[10px]">
                <span className={status === STATUSES.length - 1 ? "text-ok" : "text-paper"}>
                  {STATUSES[status]}
                </span>
                <span className="text-subtle">ETA {o.eta}</span>
              </div>
            </motion.div>
          );
        })}

      {step >= 2 && (
        <motion.p {...RISE} className="mt-auto font-mono text-[10px] text-faint">
          place_orders → track_orders
        </motion.p>
      )}
    </div>
  );
}
