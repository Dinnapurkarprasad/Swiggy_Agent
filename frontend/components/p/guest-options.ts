// Labels for the guest form choices (wording from PRD section 6). Values are the backend enum
// values in lib/types/guest.ts, so a misspelled value is a type error.
import type {
  Allergy,
  Beverage,
  Cuisine,
  FoodType,
  HungerLevel,
  Restriction,
  SpiceLevel,
} from "@/lib/types/guest";
import type { ChipOption } from "@/lib/types/guest-form";

export const FOOD_TYPE_OPTIONS: ChipOption<FoodType>[] = [
  { value: "pure_veg", label: "Pure veg", hint: "no egg" },
  { value: "eggetarian", label: "Eggetarian" },
  { value: "jain", label: "Jain", hint: "no onion, garlic, root veg" },
  { value: "vegan", label: "Vegan" },
  { value: "non_veg", label: "Non-veg" },
];

export const RESTRICTION_OPTIONS: ChipOption<Restriction>[] = [
  { value: "halal_only", label: "Halal only" },
  { value: "no_beef", label: "No beef" },
  { value: "no_pork", label: "No pork" },
  { value: "no_seafood", label: "No seafood" },
];

export const ALLERGY_OPTIONS: ChipOption<Allergy>[] = [
  { value: "nuts", label: "Nuts" },
  { value: "dairy", label: "Dairy / lactose" },
  { value: "gluten", label: "Gluten" },
  { value: "seafood_shellfish", label: "Seafood / shellfish" },
];

export const SPICE_OPTIONS: ChipOption<SpiceLevel>[] = [
  { value: "mild", label: "Mild" },
  { value: "medium", label: "Medium" },
  { value: "spicy", label: "Spicy" },
  { value: "any", label: "Doesn't matter" },
];

export const CUISINE_OPTIONS: ChipOption<Cuisine>[] = [
  { value: "north_indian", label: "North Indian" },
  { value: "south_indian", label: "South Indian" },
  { value: "biryani_mughlai", label: "Biryani / Mughlai" },
  { value: "tandoor_kebabs", label: "Tandoor / kebabs" },
  { value: "street_food_chaat", label: "Street food / chaat" },
  { value: "thali", label: "Thali" },
  { value: "chinese", label: "Chinese / Indo-Chinese" },
  { value: "thai", label: "Thai" },
  { value: "japanese", label: "Japanese" },
  { value: "pizza_italian", label: "Pizza / Italian" },
  { value: "burgers_fast_food", label: "Burgers / fast food" },
  { value: "continental", label: "Continental" },
  { value: "mexican", label: "Mexican" },
  { value: "middle_eastern", label: "Middle Eastern" },
  { value: "healthy_salads", label: "Healthy / salads" },
  { value: "anything", label: "Anything works" },
];

export const BEVERAGE_OPTIONS: ChipOption<Beverage>[] = [
  { value: "soft_drink", label: "Soft drink" },
  { value: "juice", label: "Juice" },
  { value: "lassi_buttermilk", label: "Lassi / buttermilk" },
  { value: "shake_cold_coffee", label: "Shake / cold coffee" },
  { value: "mocktail", label: "Mocktail" },
  { value: "none", label: "None" },
];

export const HUNGER_OPTIONS: ChipOption<HungerLevel>[] = [
  { value: "light", label: "Light" },
  { value: "regular", label: "Regular" },
  { value: "very_hungry", label: "Very hungry" },
];

export const DESSERT_OPTIONS: ChipOption<boolean>[] = [
  { value: true, label: "Yes please" },
  { value: false, label: "Skip it" },
];

// Tap to fill the favourite-dish box.
export const FAV_DISH_SUGGESTIONS = ["Dosa", "Biryani", "Pizza", "Paneer", "Momos"] as const;
