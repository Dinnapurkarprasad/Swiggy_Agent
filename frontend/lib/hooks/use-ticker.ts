"use client";

import { useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";

// Counts 0 → max, one step every `ms` (the first after `startDelay + ms`), then stops.
// Drives small scripted animations: render things when `tick >= n`. It starts over when the
// component remounts. With "reduce motion" on, it returns `max` at once (final state, no motion).
export function useTicker(max: number, ms: number, startDelay = 0): number {
  const reduce = useReducedMotion();
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (reduce || tick >= max) return;
    const timer = setTimeout(() => setTick((n) => n + 1), tick === 0 ? startDelay + ms : ms);
    return () => clearTimeout(timer);
  }, [tick, max, ms, startDelay, reduce]);

  return reduce ? max : tick;
}
