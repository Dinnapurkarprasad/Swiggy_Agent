// Content for the "How it works" section (design/landing-reference.dc.html).
import type { HowStep, HowStepWho } from "@/lib/types/landing";

export const HOW_STEPS: HowStep[] = [
  {
    number: "01",
    who: "you",
    title: "Create the party",
    text: "Pick a date, your saved Swiggy address and an optional budget per head.",
    effort: "about 20 seconds",
  },
  {
    number: "02",
    who: "guests",
    title: "Guests fill one form",
    text: "Diet, allergies, spice, cuisines. No login, under 30 seconds.",
    effort: "30 seconds each",
  },
  {
    number: "03",
    who: "agent",
    title: "Agent builds 3 plans",
    text: "Restaurants, dishes, quantities and coupons, all checked against every guest.",
    effort: "you do nothing",
  },
  {
    number: "04",
    who: "you",
    title: "Approve and track",
    text: "One tap places the orders. Live status and ETA per restaurant.",
    effort: "one tap",
  },
];

// "you" in paper, guests muted, the agent in the accent colour.
export const WHO_CLASS: Record<HowStepWho, string> = {
  you: "text-paper",
  guests: "text-muted-foreground",
  agent: "text-brand",
};
