"use client";

import type { Ref } from "react";

import type { ChipOption } from "@/lib/types/guest-form";

// Pill-shaped choice, same look as the landing page's chips. The real control is a native
// radio/checkbox hidden inside the label, so keyboard and screen readers work as usual.
const CHIP_CLASS =
  "group inline-flex min-h-11 cursor-pointer select-none items-center gap-2 rounded-full border border-line-strong px-4 py-2.5 text-sm text-paper transition-colors hover:border-subtle has-checked:border-brand has-checked:bg-brand/10 has-checked:text-brand has-focus-visible:ring-2 has-focus-visible:ring-ring/60 has-disabled:cursor-not-allowed has-disabled:opacity-40 has-disabled:hover:border-line-strong";

function ChipLabel<T>({ option }: { option: ChipOption<T> }) {
  return (
    <>
      <span>{option.label}</span>
      {option.hint && (
        <span className="font-mono text-xs text-subtle group-has-checked:text-brand/80">
          {option.hint}
        </span>
      )}
    </>
  );
}

// Pick one. With `allowClear`, tapping the chosen chip again clears the answer (for optional
// questions).
export function SingleChoiceChips<T>({
  name,
  options,
  value,
  onChange,
  onBlur,
  allowClear = false,
  describedBy,
  inputRef,
}: {
  name: string;
  options: ChipOption<T>[];
  value: T | null | undefined;
  onChange: (value: T | null) => void;
  onBlur?: () => void;
  allowClear?: boolean;
  describedBy?: string;
  inputRef?: Ref<HTMLInputElement>;
}) {
  return (
    <div className="flex flex-wrap gap-2">
      {options.map((option, i) => {
        const checked = value === option.value;
        return (
          <label key={option.label} className={CHIP_CLASS}>
            <input
              ref={i === 0 ? inputRef : undefined}
              type="radio"
              name={name}
              className="sr-only"
              checked={checked}
              aria-describedby={describedBy}
              onChange={() => onChange(option.value)}
              // onChange doesn't fire on an already-checked radio, so a second tap lands here.
              onClick={() => {
                if (allowClear && checked) onChange(null);
              }}
              onBlur={onBlur}
            />
            <ChipLabel option={option} />
          </label>
        );
      })}
    </div>
  );
}

// Pick several. `max` caps the picks (other chips are disabled once it's reached), and
// `exclusive` is a choice like "Anything works" that replaces every other pick.
export function MultiChoiceChips<T>({
  options,
  value,
  onChange,
  onBlur,
  max,
  exclusive,
  describedBy,
}: {
  options: ChipOption<T>[];
  value: T[];
  onChange: (value: T[]) => void;
  onBlur?: () => void;
  max?: number;
  exclusive?: T;
  describedBy?: string;
}) {
  const counted = value.filter((v) => v !== exclusive).length;

  function toggle(choice: T) {
    if (value.includes(choice)) onChange(value.filter((v) => v !== choice));
    else if (choice === exclusive) onChange([choice]);
    else onChange([...value.filter((v) => v !== exclusive), choice]);
  }

  return (
    <div className="flex flex-wrap gap-2">
      {options.map((option) => {
        const checked = value.includes(option.value);
        const full =
          max !== undefined && !checked && option.value !== exclusive && counted >= max;
        return (
          <label key={option.label} className={CHIP_CLASS}>
            <input
              type="checkbox"
              className="sr-only"
              checked={checked}
              disabled={full}
              aria-describedby={describedBy}
              onChange={() => toggle(option.value)}
              onBlur={onBlur}
            />
            <ChipLabel option={option} />
          </label>
        );
      })}
    </div>
  );
}
