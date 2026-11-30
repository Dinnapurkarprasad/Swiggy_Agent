// Content and timing for the hero's story chat (design/landing-reference.dc.html).
import type { StoryMessage, StoryTag } from "@/lib/types/landing";

export const MESSAGES: StoryMessage[] = [
  {
    who: "you (host)",
    text: "Hey everyone, let's party this Saturday! Tell me what you want to eat",
    host: true,
    hasLink: true,
  },
  { who: "Riya", text: "I want dosa!" },
  { who: "Kabir", text: "chicken biryani please!!" },
  { who: "Sana", text: "no milk for me please" },
  { who: "Aman", text: "I'm really really hungry btw" },
  { who: "Meera", text: "Jain only, no onion garlic" },
  { who: "you (host)", text: "wait… how do I order ALL of this??", host: true, panic: true },
];

export const AGENT_TAGS: StoryTag[] = [
  { tag: "dosa → South Indian", tone: "ok" },
  { tag: "biryani → non-veg", tone: "paper" },
  { tag: "no milk → dairy-free", tone: "danger" },
  { tag: "hungry → +20%", tone: "warn" },
  { tag: "Jain → no onion/garlic", tone: "warn" },
];

// Phases (one "tick" each):
//   0        empty chat
//   1–6      host invite + 5 guest messages pop in
//   7        host panics (held 2s)
//   8        agent joins; guest messages dim
//   9–13     agent adds one tag per tick
//   14       plan card wipes in (held 5s), then loop
export const PANIC_PHASE = 7;
export const AGENT_PHASE = 8;
export const LAST_TAG_PHASE = 13;
export const RESULT_PHASE = 14;

export function phaseDelayMs(phase: number): number {
  if (phase === 0) return 700;
  if (phase === PANIC_PHASE) return 2000;
  if (phase >= RESULT_PHASE) return 5000;
  return 1000;
}

// Start time of each phase, for the video progress bar: STARTS_MS[p] = when phase p begins.
export const STARTS_MS: number[] = Array.from({ length: RESULT_PHASE + 2 }, (_, p) =>
  Array.from({ length: p }, (_, k) => phaseDelayMs(k)).reduce((a, b) => a + b, 0),
);
export const TOTAL_MS = STARTS_MS[RESULT_PHASE + 1];
