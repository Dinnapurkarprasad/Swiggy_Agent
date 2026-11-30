import { Check, TriangleAlert } from "lucide-react";
import * as motion from "motion/react-client";

import { cn } from "@/lib/utils";

// Illustrative plan (design/landing-reference.dc.html). Prices in rupees, display only.
const CAP = 1000;
const ORDERS = [
  {
    title: "Order 1 · Biryani restaurant",
    total: 910,
    eta: "38 min",
    lines: [
      "2 × Chicken dum biryani (non-veg) → Aman, Riya, Kabir",
      "1 × Veg biryani → Neha, Arjun",
    ],
    note: "coupon PARTY100 applied · −₹100",
  },
  {
    title: "Order 2 · South Indian restaurant",
    total: 790,
    eta: "31 min",
    lines: [
      "3 × Plain dosa, no onion/garlic → Meera, Jinal (Jain)",
      "2 × Idli sambar, nut-free → Sana (nut allergy), Dev",
    ],
    note: null,
  },
] as const;

const PLAN_TYPES = ["Budget", "Balanced", "Max variety"] as const;

export function SamplePlan() {
  return (
    <section
      id="plan"
      className="mx-auto flex max-w-[1240px] scroll-mt-6 flex-wrap items-start gap-14 px-5 pb-10 pt-24 sm:px-8 lg:pt-28"
    >
      <div className="min-w-0 flex-[1_1_360px]">
        <p className="font-mono text-[13px] text-brand">{"// the output"}</p>
        <h2 className="mt-3.5 text-[32px] leading-[1.08] sm:text-[44px]">
          A plan you can read in ten seconds.
        </h2>
        <p className="mt-5 text-base leading-[1.6] text-muted-foreground sm:text-[17px]">
          Every dish says who it is for. Every compromise is shown. Swiggy caps each order at
          ₹1000, so the agent splits carts and tells you how many deliveries to expect.
        </p>
        <div className="mt-7 flex flex-wrap gap-2">
          {PLAN_TYPES.map((t) => (
            <span
              key={t}
              className={cn(
                "rounded-full border px-3.5 py-2 text-[13px]",
                t === "Balanced"
                  ? "border-brand text-brand"
                  : "border-line-strong text-muted-foreground",
              )}
            >
              {t}
            </span>
          ))}
        </div>
      </div>

      <div className="flex min-w-0 flex-[1_1_560px] flex-col gap-5 rounded-[18px] bg-paper p-5 text-ink sm:p-7">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <div>
            <span className="font-mono text-xs text-faint">example plan · balanced</span>
            <h3 className="mt-1.5 text-[22px] tracking-[-0.02em] sm:text-[26px]">
              2 orders · 8 guests covered
            </h3>
          </div>
          <div className="sm:text-right">
            <div className="font-heading text-[28px] font-semibold">₹1,700</div>
            <div className="text-[13px] font-medium text-ok-light">₹180 saved with coupons</div>
          </div>
        </div>

        {ORDERS.map((o, i) => (
          <div key={o.title} className="flex flex-col gap-3 rounded-xl border border-[#ddd8cc] p-4">
            <div className="flex flex-wrap justify-between gap-3">
              <span className="font-semibold">{o.title}</span>
              <span className="font-mono text-[13px]">
                ₹{o.total} / ₹{CAP} · ETA {o.eta}
              </span>
            </div>
            {/* Share of the ₹1000 cap; fills when scrolled into view. */}
            <div className="h-1.5 overflow-hidden rounded-md bg-[#e7e2d6]">
              <motion.div
                className="h-1.5 rounded-md bg-ink"
                initial={{ width: 0 }}
                whileInView={{ width: `${(o.total / CAP) * 100}%` }}
                viewport={{ once: true, amount: 0.8 }}
                transition={{ duration: 1.2, delay: i * 0.15, ease: [0.2, 0.7, 0.2, 1] }}
              />
            </div>
            <div className="flex flex-col gap-1.5 text-sm text-line-strong">
              {o.lines.map((line) => (
                <span key={line}>{line}</span>
              ))}
              {o.note && <span className="font-mono text-xs text-faint">{o.note}</span>}
            </div>
          </div>
        ))}

        <div className="flex flex-col gap-2 text-sm">
          <span className="flex items-center gap-2 font-medium text-ok-light">
            <Check className="size-4 flex-none" strokeWidth={2.6} aria-hidden />
            All 8 guests have a main they can eat · no allergen conflicts
          </span>
          <span className="flex items-center gap-2 font-medium text-warn-light">
            <TriangleAlert className="size-4 flex-none" aria-hidden />
            Jain prep not stated by Order 2&apos;s restaurant. Confirm before approving.
          </span>
          <span className="text-faint">
            Kabir&apos;s favourite (momos) was skipped to stay within 2 orders.
          </span>
        </div>
      </div>
    </section>
  );
}
