import { cn } from "@/lib/utils";

const TONE = {
  muted: "border-line text-subtle",
  ok: "border-ok/40 text-ok",
  warn: "border-warn/40 text-warn",
  danger: "border-danger/40 text-danger",
  brand: "border-brand/40 text-brand",
} as const;

export type NoticeTone = keyof typeof TONE;

// A card with an icon, a title, a line of text and an optional action. Used for empty
// states, errors and agent messages across the host pages.
export function Notice({
  icon,
  title,
  text,
  tone = "muted",
  action,
  className,
}: {
  icon: React.ReactNode;
  title: string;
  text?: React.ReactNode;
  tone?: NoticeTone;
  action?: React.ReactNode;
  className?: string;
}) {
  return (
    <section
      role="status"
      className={cn(
        "flex flex-col items-start gap-4 rounded-[18px] border border-line bg-panel p-6 sm:p-7",
        className,
      )}
    >
      <span className={cn("grid size-10 place-items-center rounded-full border", TONE[tone])}>
        {icon}
      </span>
      <div className="flex flex-col gap-1.5">
        <h2 className="text-[22px] leading-[1.15]">{title}</h2>
        {text && <p className="text-[15px] leading-[1.6] text-muted-foreground">{text}</p>}
      </div>
      {action}
    </section>
  );
}

// Inline error line under a button or form.
export function InlineError({ children }: { children: React.ReactNode }) {
  return (
    <p
      role="alert"
      className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger"
    >
      {children}
    </p>
  );
}
