"use client";

import {
  BookOpenText,
  Check,
  ClipboardCheck,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Store,
  Users,
} from "lucide-react";
import { motion, useReducedMotion } from "motion/react";

import { useNow } from "@/lib/hooks/use-now";
import type { AgentNode, AgentRun } from "@/lib/types/agent";
import { cn } from "@/lib/utils";

type Step = { node: AgentNode; title: string; detail: string; icon: React.ReactNode };

// The planning half of the graph (app/agent/graph.py), in the order it runs.
const STEPS: Step[] = [
  {
    node: "aggregate_responses",
    title: "Reading guest answers",
    detail: "Diets, allergies, spice, cuisines and hunger",
    icon: <Users className="size-4" aria-hidden />,
  },
  {
    node: "discover_restaurants",
    title: "Finding open restaurants",
    detail: "Searching Swiggy near your address",
    icon: <Store className="size-4" aria-hidden />,
  },
  {
    node: "fetch_menus_and_coupons",
    title: "Reading menus and coupons",
    detail: "Only in-stock dishes, with live prices",
    icon: <BookOpenText className="size-4" aria-hidden />,
  },
  {
    node: "generate_plans",
    title: "Drafting meal plans",
    detail: "Picking dishes so everyone has a main",
    icon: <Sparkles className="size-4" aria-hidden />,
  },
  {
    node: "validate_plans",
    title: "Checking every plan",
    detail: "Allergens, coverage and the ₹1000 cap, in code",
    icon: <ShieldCheck className="size-4" aria-hidden />,
  },
  {
    node: "host_approval",
    title: "Plans ready for you",
    detail: "Nothing is ordered until you approve",
    icon: <ClipboardCheck className="size-4" aria-hidden />,
  },
];
const GATHER: AgentNode[] = ["aggregate_responses", "discover_restaurants", "fetch_menus_and_coupons"];

type StepState = "done" | "active" | "pending";

function activeIndex(run: AgentRun, regenerating: boolean): number {
  const nodes = run.completed_nodes;
  const lastApproval = nodes.lastIndexOf("host_approval");
  // After "try again", the graph jumps back to generate_plans: the data is already gathered.
  const done = new Set<AgentNode>(lastApproval >= 0 ? nodes.slice(lastApproval + 1) : nodes);
  if (lastApproval >= 0 || regenerating) GATHER.forEach((n) => done.add(n));
  const current = STEPS.findIndex((s) => s.node === run.current_node);
  if (current >= 0) return current;
  const next = STEPS.findIndex((s) => !done.has(s.node));
  return next < 0 ? STEPS.length - 1 : next;
}

// Live view of the agent working: a timeline that ticks as nodes finish.
export function AgentProgress({ run, regenerating }: { run: AgentRun; regenerating: boolean }) {
  const reduce = useReducedMotion();
  const now = useNow();
  const active = activeIndex(run, regenerating);
  const again = regenerating || run.completed_nodes.includes("host_approval");
  const seconds = Math.max(0, Math.round((now - new Date(run.started_at).getTime()) / 1000));

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 font-mono text-[12px] text-brand">
            <LoaderCircle className="size-3.5 animate-spin" aria-hidden />
            {again ? "re-planning" : "working"} · {seconds}s
          </p>
          <h3 className="mt-2 text-[24px] leading-tight sm:text-[28px]">
            {again ? "Making new plans" : "The agent is planning"}
          </h3>
        </div>
        {run.attempts > 1 && (
          <span className="inline-flex items-center gap-1.5 rounded-full border border-warn/40 px-3 py-1 font-mono text-[12px] text-warn">
            <RefreshCw className="size-3" aria-hidden /> attempt {run.attempts}
          </span>
        )}
      </div>

      {run.host_feedback && again && (
        <p className="rounded-xl border border-line bg-ink px-4 py-3 text-sm text-muted-foreground">
          <span className="font-mono text-[12px] text-subtle">your note · </span>
          {run.host_feedback}
        </p>
      )}

      <ol className="relative flex flex-col" aria-live="polite">
        {STEPS.map((step, i) => {
          const state: StepState = i < active ? "done" : i === active ? "active" : "pending";
          return (
            <li key={step.node} className="relative flex gap-4 pb-5 last:pb-0">
              {i < STEPS.length - 1 && (
                <span aria-hidden className="absolute left-[17px] top-10 bottom-1 w-px bg-line">
                  <motion.span
                    className="block w-px bg-brand"
                    initial={false}
                    animate={{ height: state === "done" ? "100%" : "0%" }}
                    transition={{ duration: reduce ? 0 : 0.5, ease: "easeOut" }}
                  />
                </span>
              )}
              <span
                className={cn(
                  "relative z-10 grid size-9 flex-none place-items-center rounded-full border transition-colors",
                  state === "done" && "border-brand bg-brand text-ink",
                  state === "active" && "border-brand bg-brand/15 text-brand",
                  state === "pending" && "border-line-strong bg-panel text-faint",
                )}
              >
                {state === "done" ? (
                  <motion.span
                    initial={reduce ? false : { scale: 0.4, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ type: "spring", stiffness: 500, damping: 24 }}
                  >
                    <Check className="size-4" strokeWidth={3} aria-hidden />
                  </motion.span>
                ) : (
                  step.icon
                )}
                {state === "active" && !reduce && (
                  <motion.span
                    aria-hidden
                    className="absolute inset-0 rounded-full border border-brand"
                    animate={{ scale: [1, 1.45], opacity: [0.7, 0] }}
                    transition={{ duration: 1.4, repeat: Infinity, ease: "easeOut" }}
                  />
                )}
              </span>
              <div className="flex min-w-0 flex-col gap-0.5 pt-1.5">
                <span
                  className={cn(
                    "font-medium",
                    state === "pending" ? "text-faint" : "text-paper",
                  )}
                >
                  {step.title}
                  {state === "active" && <span className="sr-only"> (in progress)</span>}
                </span>
                <span className={cn("text-[13px]", state === "pending" ? "text-faint" : "text-subtle")}>
                  {step.detail}
                </span>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
