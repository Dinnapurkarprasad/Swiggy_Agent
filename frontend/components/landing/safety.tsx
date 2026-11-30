"use client";

import { Check, RotateCw } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";

import { cn } from "@/lib/utils";

const RETRY_REASONS = ["cheaper", "more biryani", "one restaurant only"] as const;

// "Human in the loop": a toy Approve button and re-plan chips. Nothing is sent anywhere.
export function Safety() {
  const [approved, setApproved] = useState(false);
  const [reason, setReason] = useState<string | null>(null);

  const hint = approved
    ? "place_orders → track_orders"
    : reason
      ? `agent re-plans with your note: "${reason}"`
      : "tap to try it";

  return (
    <section id="safety" className="mx-auto max-w-[1240px] scroll-mt-6 px-5 pb-10 pt-24 sm:px-8 lg:pt-28">
      <div className="flex flex-wrap items-center gap-12 rounded-[20px] border border-line px-5 py-10 sm:px-12 sm:py-14">
        <div className="min-w-0 flex-[1_1_420px]">
          <p className="font-mono text-[13px] text-brand">{"// human in the loop"}</p>
          <h2 className="mt-3.5 text-[32px] leading-[1.08] sm:text-[44px]">
            Nothing gets ordered until you tap Approve.
          </h2>
          <p className="mt-5 text-base leading-[1.6] text-muted-foreground sm:text-[17px]">
            The agent plans. Code checks allergens, stock and the ₹1000 cap. You decide. Don&apos;t
            like a plan? Tell it why and it tries again.
          </p>
        </div>

        <div className="flex min-w-0 flex-[1_1_360px] flex-col gap-3.5">
          <div className="flex flex-wrap gap-2">
            {RETRY_REASONS.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => {
                  setApproved(false);
                  setReason(r);
                }}
                aria-pressed={reason === r && !approved}
                className={cn(
                  "inline-flex min-h-11 items-center gap-1.5 rounded-full border px-4 py-2.5 text-sm transition-colors",
                  reason === r && !approved
                    ? "border-brand text-brand"
                    : "border-line-strong text-paper hover:border-subtle",
                )}
              >
                <RotateCw className="size-3.5" aria-hidden />
                {r}
              </button>
            ))}
          </div>

          <motion.button
            type="button"
            onClick={() => setApproved((a) => !a)}
            whileTap={{ scale: 0.97 }}
            className={cn(
              "flex min-h-[60px] items-center justify-center gap-2.5 rounded-[14px] px-6 py-4 text-base font-semibold text-ink transition-colors duration-300 sm:text-lg",
              approved ? "bg-ok" : "bg-brand hover:bg-brand/90",
            )}
          >
            {approved ? (
              <>
                <Check className="size-5" aria-hidden />
                Approved · placing 2 orders
              </>
            ) : (
              "Approve Balanced plan · ₹1,700"
            )}
          </motion.button>
          <span aria-live="polite" className="text-center font-mono text-xs text-subtle">
            {hint}
          </span>
        </div>
      </div>
    </section>
  );
}
