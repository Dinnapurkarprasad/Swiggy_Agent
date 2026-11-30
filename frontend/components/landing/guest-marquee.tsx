import type { GuestChip, GuestChipTone } from "@/lib/types/landing";
import { cn } from "@/lib/utils";

// Example guests, from design/landing-reference.dc.html.
const GUESTS: GuestChip[] = [
  { name: "Riya", tag: "non-veg · extra spicy", tone: "muted" },
  { name: "Meera", tag: "Jain", tone: "warn" },
  { name: "Sana", tag: "nut allergy", tone: "danger" },
  { name: "Arjun", tag: "pure veg · spicy", tone: "muted" },
  { name: "Kabir", tag: "loves momos", tone: "muted" },
  { name: "Jinal", tag: "Jain · mild", tone: "warn" },
  { name: "Dev", tag: "vegan", tone: "ok" },
  { name: "Aman", tag: "no pork · very hungry", tone: "muted" },
  { name: "Neha", tag: "eggetarian · dessert yes", tone: "muted" },
];

// Text colour per tone; also used by the guests demo in step-visuals.tsx.
export const GUEST_TONE_CLASS: Record<GuestChipTone, string> = {
  muted: "text-muted-foreground",
  warn: "text-warn",
  danger: "text-danger",
  ok: "text-ok",
};

// Endless strip of guest chips. Pure CSS animation (no JS): it pauses on hover and stops
// completely for visitors with "reduce motion" turned on.
export function GuestMarquee() {
  return (
    <section
      aria-label="Example guest preferences"
      className="mt-10 overflow-hidden border-y border-panel-3 py-[22px]"
    >
      <div className="flex w-max animate-marquee hover:[animation-play-state:paused] motion-reduce:animate-none">
        {/* Same list twice: the second copy fills the gap as the first slides out. */}
        <ChipRow />
        <ChipRow hidden />
      </div>
    </section>
  );
}

function ChipRow({ hidden = false }: { hidden?: boolean }) {
  return (
    // pr-3 = the gap between the two copies, so the -50% jump is invisible.
    <ul className="flex gap-3 pr-3" aria-hidden={hidden || undefined}>
      {GUESTS.map((g) => (
        <li
          key={g.name}
          className="inline-flex items-center gap-2.5 whitespace-nowrap rounded-full border border-line px-3.5 py-2 text-sm"
        >
          <span className="font-semibold">{g.name}</span>
          <span className={cn("font-mono text-xs", GUEST_TONE_CLASS[g.tone])}>{g.tag}</span>
        </li>
      ))}
    </ul>
  );
}
