"use client";

import { MotionConfig } from "motion/react";

// "user" = follow the visitor's OS "reduce motion" setting: movement animations are skipped.
export function MotionProvider({ children }: { children: React.ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
