import { cn } from "@/lib/utils";

// "dawat." wordmark with the orange full stop. Size it with a text-* class.
export function Wordmark({ className }: { className?: string }) {
  return (
    <span className={cn("font-heading font-bold tracking-[-0.04em] text-paper", className)}>
      dawat<span className="text-brand">.</span>
    </span>
  );
}
