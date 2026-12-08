// Guest form shapes (backend: app/schemas/guest.py, enums in app/models/enums.py).
// The enum values below mirror the backend exactly. Change them in enums.py first, then here.
import { z } from "zod";

export const FOOD_TYPES = ["pure_veg", "eggetarian", "jain", "vegan", "non_veg"] as const;
export const RESTRICTIONS = ["halal_only", "no_beef", "no_pork", "no_seafood"] as const;
export const ALLERGIES = ["nuts", "dairy", "gluten", "seafood_shellfish"] as const;
export const SPICE_LEVELS = ["mild", "medium", "spicy", "any"] as const;
export const CUISINES = [
  "north_indian",
  "south_indian",
  "biryani_mughlai",
  "tandoor_kebabs",
  "street_food_chaat",
  "thali",
  "chinese",
  "thai",
  "japanese",
  "pizza_italian",
  "burgers_fast_food",
  "continental",
  "mexican",
  "middle_eastern",
  "healthy_salads",
  "anything",
] as const;
export const BEVERAGES = [
  "soft_drink",
  "juice",
  "lassi_buttermilk",
  "shake_cold_coffee",
  "mocktail",
  "none",
] as const;
export const HUNGER_LEVELS = ["light", "regular", "very_hungry"] as const;

export type FoodType = (typeof FOOD_TYPES)[number];
export type Restriction = (typeof RESTRICTIONS)[number];
export type Allergy = (typeof ALLERGIES)[number];
export type SpiceLevel = (typeof SPICE_LEVELS)[number];
export type Cuisine = (typeof CUISINES)[number];
export type Beverage = (typeof BEVERAGES)[number];
export type HungerLevel = (typeof HUNGER_LEVELS)[number];

// Same limits as GuestResponseCreate.
export const MAX_PLUS_ONES = 3;
export const MAX_CUISINES = 3;
const NAME_MAX = 50;
const OTHER_ALLERGY_MAX = 100;
const FAV_DISH_MAX = 60;

// Client-side copy of the backend's form rules, so guests see errors before submitting.
export const guestFormSchema = z
  .object({
    name: z
      .string()
      .trim()
      .min(1, "Tell us your name")
      .max(NAME_MAX, `Keep it under ${NAME_MAX} characters`),
    food_type: z.enum(FOOD_TYPES, { error: "Pick what you eat" }),
    spice: z.enum(SPICE_LEVELS, { error: "Pick a spice level" }),
    plus_ones: z.number().int().min(0).max(MAX_PLUS_ONES),
    kids: z.boolean(),
    restrictions: z.array(z.enum(RESTRICTIONS)),
    allergies: z.array(z.enum(ALLERGIES)),
    other_allergy: z
      .string()
      .trim()
      .max(OTHER_ALLERGY_MAX, `Keep it under ${OTHER_ALLERGY_MAX} characters`),
    cuisines: z
      .array(z.enum(CUISINES))
      .max(MAX_CUISINES, `Pick at most ${MAX_CUISINES} cuisines`)
      .refine((c) => !(c.includes("anything") && c.length > 1), {
        error: "“Anything works” can't be combined with other cuisines",
      }),
    fav_dish: z.string().trim().max(FAV_DISH_MAX, `Keep it under ${FAV_DISH_MAX} characters`),
    beverage: z.enum(BEVERAGES).nullable(),
    hunger: z.enum(HUNGER_LEVELS).nullable(),
    dessert: z.boolean().nullable(),
  })
  .refine((f) => f.restrictions.length === 0 || f.food_type === "non_veg", {
    error: "Restrictions only apply to non-veg guests",
    path: ["restrictions"],
  });

// What the form holds while the guest fills it in, and after validation.
export type GuestFormInput = z.input<typeof guestFormSchema>;
export type GuestFormValues = z.output<typeof guestFormSchema>;

// Request body of POST /parties/{id}/responses (GuestResponseCreate).
export type GuestResponseCreate = {
  name: string;
  food_type: FoodType;
  spice: SpiceLevel;
  plus_ones: number;
  kids: boolean;
  restrictions: Restriction[];
  allergies: Allergy[];
  other_allergy: string | null;
  cuisines: Cuisine[];
  fav_dish: string | null;
  beverage: Beverage | null;
  hunger: HungerLevel | null;
  dessert: boolean | null;
};

// Response of POST /parties/{id}/responses (GuestResponseCreated).
export type GuestResponseCreated = {
  id: string;
  party_id: string;
  name: string;
};

// A full response as the host sees it (GuestResponseOut). Never shown to other guests.
export type GuestResponseOut = {
  id: string;
  name: string;
  food_type: FoodType;
  spice: SpiceLevel;
  plus_ones: number;
  kids: boolean;
  restrictions: Restriction[];
  allergies: Allergy[];
  other_allergy: string | null;
  cuisines: Cuisine[];
  fav_dish: string | null;
  beverage: Beverage | null;
  hunger: HungerLevel | null;
  dessert: boolean | null;
  created_at: string;
};
