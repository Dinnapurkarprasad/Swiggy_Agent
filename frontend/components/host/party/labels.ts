// Readable labels for the guest-form enums, reused from the guest form's option lists.
import {
  ALLERGY_OPTIONS,
  BEVERAGE_OPTIONS,
  CUISINE_OPTIONS,
  FOOD_TYPE_OPTIONS,
  HUNGER_OPTIONS,
  RESTRICTION_OPTIONS,
  SPICE_OPTIONS,
} from "@/components/p/guest-options";
import type { ChipOption } from "@/lib/types/guest-form";

function lookup<T extends string>(options: ChipOption<T>[]): Record<T, string> {
  return Object.fromEntries(options.map((o) => [o.value, o.label])) as Record<T, string>;
}

export const FOOD_TYPE_LABEL = lookup(FOOD_TYPE_OPTIONS);
export const RESTRICTION_LABEL = lookup(RESTRICTION_OPTIONS);
export const ALLERGY_LABEL = lookup(ALLERGY_OPTIONS);
export const SPICE_LABEL = lookup(SPICE_OPTIONS);
export const CUISINE_LABEL = lookup(CUISINE_OPTIONS);
export const BEVERAGE_LABEL = lookup(BEVERAGE_OPTIONS);
export const HUNGER_LABEL = lookup(HUNGER_OPTIONS);
