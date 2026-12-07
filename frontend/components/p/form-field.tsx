import { cn } from "@/lib/utils";

// Shared look for one question on the guest form: label, optional hint, the controls and an
// error. Chip groups render as a <fieldset> whose <legend> labels every chip; single inputs
// pass `as="div"` with `labelFor` and are labelled with <label htmlFor>.
export function FormField({
  label,
  hint,
  required = false,
  error,
  errorId,
  as: Tag = "fieldset",
  labelFor,
  className,
  children,
}: {
  label: string;
  hint?: string;
  required?: boolean;
  error?: string;
  errorId?: string;
  as?: "fieldset" | "div";
  labelFor?: string;
  className?: string;
  children: React.ReactNode;
}) {
  const labelClass = "p-0 font-heading text-[17px] font-semibold tracking-[-0.02em] text-paper";
  const labelContent = (
    <>
      {label}
      {required && (
        <span className="ml-1 text-brand" aria-hidden>
          *
        </span>
      )}
    </>
  );

  return (
    <Tag className={cn("min-w-0", className)}>
      {Tag === "fieldset" ? (
        <legend className={labelClass}>{labelContent}</legend>
      ) : (
        <label htmlFor={labelFor} className={cn(labelClass, "block")}>
          {labelContent}
        </label>
      )}
      {hint && <p className="mt-1 text-sm text-subtle">{hint}</p>}
      <div className="mt-3">{children}</div>
      {error && (
        <p id={errorId} role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      )}
    </Tag>
  );
}

// Text box styled to the dark palette. text-base (16px) stops iOS zooming in on focus.
export const INPUT_CLASS =
  "h-12 w-full rounded-xl border border-line-strong bg-panel px-4 text-base text-paper outline-none transition-colors placeholder:text-faint hover:border-subtle focus-visible:border-brand aria-invalid:border-danger";
