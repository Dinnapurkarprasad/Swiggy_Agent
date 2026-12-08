import { PulseDot } from "@/components/landing/pulse-dot";
import type { PartyStatus } from "@/lib/types/party";
import { cn } from "@/lib/utils";

const STATUS: Record<PartyStatus, { label: string; className: string; dot: string; live?: boolean }> =
  {
    collecting: {
      label: "Collecting answers",
      className: "border-line-strong text-paper",
      dot: "bg-ok",
      live: true,
    },
    planning: {
      label: "Agent planning",
      className: "border-brand/50 text-brand",
      dot: "bg-brand",
      live: true,
    },
    awaiting_approval: {
      label: "Plans ready",
      className: "border-warn/50 text-warn",
      dot: "bg-warn",
      live: true,
    },
    ordering: {
      label: "Ordering",
      className: "border-brand/50 text-brand",
      dot: "bg-brand",
      live: true,
    },
    done: { label: "Ordered", className: "border-ok/50 text-ok", dot: "bg-ok" },
    cancelled: { label: "Cancelled", className: "border-line text-subtle", dot: "bg-faint" },
  };

export function StatusBadge({ status, className }: { status: PartyStatus; className?: string }) {
  const s = STATUS[status];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1 font-mono text-xs",
        s.className,
        className,
      )}
    >
      {s.live ? (
        <PulseDot className={s.dot} />
      ) : (
        <span aria-hidden className={cn("size-[7px] rounded-full", s.dot)} />
      )}
      {s.label}
    </span>
  );
}
