"use client";

import { motion, useReducedMotion } from "motion/react";

import { cn } from "@/lib/utils";

// Small dot that "breathes" (opacity 1 → 0.35 → 1, 1.4s loop). Colour it with a bg-* class.
export function PulseDot({ className }: { className?: string }) {
  const reduce = useReducedMotion();
  return (
    <motion.span
      aria-hidden
      className={cn("inline-block size-[7px] flex-none rounded-full", className)}
      animate={reduce ? undefined : { opacity: [1, 0.35, 1] }}
      transition={{ duration: 1.4, ease: "easeInOut", repeat: Infinity }}
    />
  );
}
