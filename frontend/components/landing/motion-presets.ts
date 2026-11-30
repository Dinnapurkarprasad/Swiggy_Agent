// Enter animations shared across landing sections (timings from the design's CSS keyframes).
import type { MotionPreset } from "@/lib/types/landing";

// "pop": rise 8px while scaling 0.94 → 1.02 → 1.
export const POP: MotionPreset = {
  initial: { opacity: 0, y: 8, scale: 0.94 },
  animate: { opacity: 1, y: 0, scale: [0.94, 1.02, 1] },
  transition: { duration: 0.45, ease: [0.2, 0.8, 0.2, 1.1] as const },
};

// "rise": fade up 10px.
export const RISE: MotionPreset = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.5, ease: [0.2, 0.7, 0.2, 1] as const },
};
