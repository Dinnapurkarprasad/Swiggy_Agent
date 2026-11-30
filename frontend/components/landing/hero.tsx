import { ArrowRight } from "lucide-react";
import type { Variants } from "motion/react";
import * as motion from "motion/react-client";
import Link from "next/link";

import { PulseDot } from "@/components/landing/pulse-dot";
import { StoryChat } from "@/components/landing/story-chat";

// Hero load: each element fades up 10px over 0.5s, 80ms apart.
const container: Variants = { hidden: {}, show: { transition: { staggerChildren: 0.08 } } };
const rise: Variants = {
  hidden: { opacity: 0, y: 10 },
  show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.2, 0.7, 0.2, 1] as const } },
};

export function Hero() {
  return (
    <motion.section
      variants={container}
      initial="hidden"
      animate="show"
      // lg: fill the space left under the nav, centre vertically, keep text + chat side by side.
      className="mx-auto flex w-full max-w-[1240px] flex-wrap items-center justify-between gap-16 px-5 pb-10 pt-8 sm:px-8 sm:pt-12 lg:min-h-0 lg:flex-1 lg:flex-nowrap lg:gap-12 lg:py-6 xl:gap-16"
    >
      <div className="min-w-0 flex-[1_1_460px]">
        <motion.div
          variants={rise}
          className="inline-flex items-center gap-2 rounded-full border border-line px-3 py-1.5 font-mono text-xs text-muted-foreground"
        >
          <PulseDot className="bg-brand" />
          agent online · orders via your Swiggy account
        </motion.div>

        <motion.h1
          variants={rise}
          className="mt-6 text-[40px] leading-[1.02] tracking-[-0.035em] sm:text-[52px] lg:text-[64px]"
        >
          Share one link.
          <br />
          The agent sorts <span className="text-brand">every plate.</span>
        </motion.h1>

        <motion.p
          variants={rise}
          className="mt-6 max-w-[520px] text-base leading-[1.6] text-muted-foreground sm:text-lg"
        >
          Guests tell you what they eat in 30 seconds. The dawat agent searches Swiggy, works
          around every allergy, Jain, veg and non-veg need, applies coupons, and waits for your OK
          before ordering anything.
        </motion.p>

        <motion.div variants={rise} className="mt-8 flex flex-wrap gap-3">
          <Link
            href="/host"
            className="inline-flex min-h-12 items-center gap-2.5 rounded-xl bg-brand px-[22px] py-3.5 text-base font-semibold text-ink transition-colors hover:bg-brand/90"
          >
            Create a party
            <ArrowRight className="size-[18px]" aria-hidden />
          </Link>
          <a
            href="#plan"
            className="inline-flex min-h-12 items-center rounded-xl border border-line-strong px-[22px] py-3.5 text-base font-medium text-paper transition-colors hover:border-subtle hover:text-white"
          >
            See a sample plan
          </a>
        </motion.div>
      </div>

      {/* Story chat: same rise, appearing with the paragraph (≈160ms). */}
      <motion.div variants={rise} className="mx-auto w-full max-w-[440px] min-w-0 flex-[0_1_440px]">
        <StoryChat />
      </motion.div>
    </motion.section>
  );
}
