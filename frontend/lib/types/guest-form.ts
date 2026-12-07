// UI-only types for the guest form components (components/p/).

// One tappable choice in a chip group. `hint` is a short note shown after the label.
export type ChipOption<T> = {
  value: T;
  label: string;
  hint?: string;
};
