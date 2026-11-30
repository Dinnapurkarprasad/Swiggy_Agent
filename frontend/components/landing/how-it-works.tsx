"use client";

import {
  AnimatePresence,
  motion,
  useInView,
  useMotionValueEvent,
  useReducedMotion,
  useScroll,
  useSpring,
} from "motion/react";
import { useRef, useState } from "react";

import { HOW_STEPS, WHO_CLASS } from "@/components/landing/how-steps";
import { PulseDot } from "@/components/landing/pulse-dot";
import { StepVisual } from "@/components/landing/step-visuals";
import type { HowStep } from "@/lib/types/landing";
import { cn } from "@/lib/utils";

// Desktop: the section pins to the screen and scrolling walks through the 4 steps.
// Phones: steps stack, and each demo plays when it scrolls into view.
export function HowItWorks() {
  return (
    <section id="how" className="mx-auto max-w-[1240px] px-5 sm:px-8">
      <div className="pb-10 pt-24 lg:hidden">
        <Heading />
        <MobileSteps />
      </div>
      <PinnedSteps />
    </section>
  );
}

function Heading() {
  return (
    <div>
      <p className="font-mono text-[13px] text-brand">{"// how it works"}</p>
      <h2 className="mt-3.5 max-w-[640px] text-[32px] leading-[1.08] sm:text-[44px]">
        Four steps. You only do the first and the last.
      </h2>
    </div>
  );
}

/* ── Desktop: pinned, scroll-driven ───────────────────────────────────────────────────── */

function PinnedSteps() {
  // The outer div is 320vh tall; its inner div is `sticky top-0 h-svh`, so it stays on screen
  // while the outer div scrolls past. scrollYProgress goes 0 → 1 over that distance.
  const ref = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const [active, setActive] = useState(0);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });
  const rail = useSpring(scrollYProgress, { stiffness: 160, damping: 30, restDelta: 0.001 });

  // Split the scroll into 4 equal parts: 0–25% is step 1, 25–50% step 2, and so on.
  useMotionValueEvent(scrollYProgress, "change", (p) => {
    setActive(Math.min(HOW_STEPS.length - 1, Math.floor(p * HOW_STEPS.length)));
  });

  // Clicking a step scrolls to the middle of its part.
  function jumpTo(i: number) {
    const el = ref.current;
    if (!el) return;
    const top = el.getBoundingClientRect().top + window.scrollY;
    const range = el.offsetHeight - window.innerHeight;
    window.scrollTo({
      top: top + (range * (i + 0.5)) / HOW_STEPS.length,
      behavior: reduce ? "auto" : "smooth",
    });
  }

  return (
    <div ref={ref} className="relative hidden h-[320vh] lg:block">
      <div className="sticky top-0 flex h-svh flex-col justify-center gap-12 py-10">
        <Heading />

        <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,500px)] items-center gap-16">
          <ol className="relative flex flex-col gap-1">
            {/* Progress rail behind the dots. It follows the scroll position live, so it needs
                motion's `style` prop (a MotionValue); a Tailwind class can't do that. */}
            <span
              aria-hidden
              className="absolute bottom-7 left-[7px] top-7 w-0.5 overflow-hidden rounded bg-panel-3"
            >
              <motion.span className="block h-full origin-top bg-brand" style={{ scaleY: rail }} />
            </span>

            {HOW_STEPS.map((step, i) => {
              const isActive = i === active;
              return (
                <li key={step.number}>
                  <button
                    type="button"
                    onClick={() => jumpTo(i)}
                    aria-current={isActive ? "step" : undefined}
                    className={cn(
                      "flex w-full gap-5 rounded-xl py-3 pr-3 text-left transition-opacity duration-300",
                      isActive ? "opacity-100" : "opacity-40 hover:opacity-70",
                    )}
                  >
                    <span
                      className={cn(
                        "relative mt-0.5 size-4 flex-none rounded-full border-2 transition-colors duration-300",
                        i < active
                          ? "border-brand bg-brand"
                          : isActive
                            ? "border-brand bg-ink"
                            : "border-line-strong bg-ink",
                      )}
                    />
                    <span className="flex min-w-0 flex-col gap-1.5">
                      <span className={cn("font-mono text-xs", WHO_CLASS[step.who])}>
                        {step.number} · {step.who}
                      </span>
                      <span className="font-heading text-[22px] font-semibold tracking-[-0.03em]">
                        {step.title}
                      </span>
                      {/* Description opens only on the active step (0fr → 1fr grid-row trick). */}
                      <span
                        className={cn(
                          "grid transition-all duration-300",
                          isActive ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0",
                        )}
                      >
                        <span className="overflow-hidden">
                          <span className="block max-w-[420px] text-[15px] leading-[1.55] text-muted-foreground">
                            {step.text}
                          </span>
                        </span>
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>

          <StepFrame step={HOW_STEPS[active]}>
            {/* Old demo slides up and out, new one slides in; `key` remounts it so it replays. */}
            <AnimatePresence mode="wait" initial={false}>
              <motion.div
                key={active}
                className="h-full"
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -14 }}
                transition={{ duration: 0.3, ease: [0.2, 0.7, 0.2, 1] }}
              >
                <StepVisual index={active} />
              </motion.div>
            </AnimatePresence>
          </StepFrame>
        </div>
      </div>
    </div>
  );
}

/* ── Phones: stacked ──────────────────────────────────────────────────────────────────── */

function MobileSteps() {
  return (
    <ol className="mt-10 flex flex-col gap-12">
      {HOW_STEPS.map((step, i) => (
        <li key={step.number} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <span className={cn("font-mono text-xs", WHO_CLASS[step.who])}>
              {step.number} · {step.who}
            </span>
            <h3 className="text-[22px]">{step.title}</h3>
            <p className="text-[15px] leading-[1.55] text-muted-foreground">{step.text}</p>
          </div>
          <InViewDemo step={step} index={i} />
        </li>
      ))}
    </ol>
  );
}

function InViewDemo({ step, index }: { step: HowStep; index: number }) {
  const ref = useRef<HTMLDivElement>(null);
  // Mount the demo (which starts it) once half of the frame is on screen.
  const inView = useInView(ref, { once: true, amount: 0.5 });
  return (
    <div ref={ref}>
      <StepFrame step={step}>{inView && <StepVisual index={index} />}</StepFrame>
    </div>
  );
}

/* ── Shared demo window ───────────────────────────────────────────────────────────────── */

function StepFrame({ step, children }: { step: HowStep; children: React.ReactNode }) {
  return (
    <div
      className={cn(
        "flex flex-col overflow-hidden rounded-[20px] border bg-panel transition-colors duration-500",
        step.who === "agent" ? "border-brand" : "border-line",
      )}
    >
      <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3 font-mono text-[11px]">
        <span className={WHO_CLASS[step.who]}>
          {step.number} · {step.who}
        </span>
        <span className="flex items-center gap-1.5 text-subtle">
          {step.who === "agent" && <PulseDot className="size-1.5 bg-brand" />}
          {step.effort}
        </span>
      </div>
      <div className="h-[380px] p-4">{children}</div>
    </div>
  );
}
