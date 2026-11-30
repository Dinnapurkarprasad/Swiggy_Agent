// Types for the landing page (components/landing/).
import type { TargetAndTransition, Transition } from "motion/react";

// A reusable enter animation: spread onto a motion element as {...PRESET}.
export type MotionPreset = {
  initial: TargetAndTransition;
  animate: TargetAndTransition;
  transition: Transition;
};

// "How it works" steps (components/landing/how-steps.ts).
export type HowStepWho = "you" | "guests" | "agent";

export type HowStep = {
  number: string;
  who: HowStepWho;
  title: string;
  text: string;
  effort: string; // how long it takes that person, shown in the demo window header
};

export type StoryMessage = {
  who: string;
  text: string;
  host?: boolean; // the host's own message: right-aligned, light bubble
  panic?: boolean; // the "how do I order ALL of this??" message: red border + shake
  hasLink?: boolean; // shows the party link chip
};

export type StoryTagTone = "ok" | "paper" | "danger" | "warn";

// Chip in the scrolling guest marquee (components/landing/guest-marquee.tsx).
export type GuestChipTone = "muted" | "warn" | "danger" | "ok";

export type GuestChip = {
  name: string;
  tag: string;
  tone: GuestChipTone;
};

export type StoryTag = {
  tag: string;
  tone: StoryTagTone;
};
