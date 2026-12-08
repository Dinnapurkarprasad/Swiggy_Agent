"""Can this guest eat this dish? Safety rules in code (CLAUDE.md §3).

check_dish() returns blocks and warnings:
- a block means the dish must never be given to this guest (wrong diet, an allergen in the
  text, onion/garlic for a Jain guest, pork for a halal guest);
- a warning means it's allowed, but something can't be confirmed from Swiggy's data and the
  host should know (Jain or halal prep not stated, allergens not listed).

The same function is used twice: to pre-filter what the LLM may choose from, and again in
validate_plans to re-check what it chose. The LLM can't override it.
"""

from pydantic import BaseModel

from app.models.enums import Allergy, FoodType, Restriction
from app.planner.dish import DishFacts, Meat, VegKind, mentions
from app.planner.guests import GuestProfile

_VEG_DIETS = {FoodType.PURE_VEG, FoodType.JAIN, FoodType.VEGAN, FoodType.EGGETARIAN}

_RESTRICTED_MEAT: dict[Restriction, Meat] = {
    Restriction.NO_BEEF: Meat.BEEF,
    Restriction.NO_PORK: Meat.PORK,
    Restriction.NO_SEAFOOD: Meat.SEAFOOD,
}


class DishVerdict(BaseModel):
    blocks: list[str] = []  # reasons the guest must not get this dish
    warnings: list[str] = []  # allowed, but the host must confirm something

    @property
    def ok(self) -> bool:
        return not self.blocks


def check_dish(
    dish_name: str, dish_text: str, facts: DishFacts, guest: GuestProfile
) -> DishVerdict:
    """Check one dish against one guest. dish_text is the name plus description."""
    blocks: list[str] = []
    warnings: list[str] = []
    diet = guest.food_type

    # ── Diet ──────────────────────────────────────────────────────────────────────────
    if diet in _VEG_DIETS:
        if facts.veg_kind is VegKind.UNKNOWN:
            blocks.append(f"{dish_name}: Swiggy doesn't say if it's veg")
        elif facts.veg_kind is VegKind.NON_VEG:
            blocks.append(f"{dish_name} is non-veg")
        elif facts.veg_kind is VegKind.EGG and diet is not FoodType.EGGETARIAN:
            blocks.append(f"{dish_name} has egg")

    if diet is FoodType.JAIN:
        if facts.jain_unsafe and not facts.jain_stated:
            blocks.append(f"{dish_name} has onion, garlic or root vegetables")
        elif not facts.jain_stated:
            warnings.append(f"Jain prep not confirmed for {dish_name}")

    if diet is FoodType.VEGAN:
        if Allergy.DAIRY in facts.allergens:
            blocks.append(f"{dish_name} has dairy")
        elif not facts.vegan_stated:
            warnings.append(f"Vegan prep not confirmed for {dish_name}")

    # ── Non-veg restrictions ──────────────────────────────────────────────────────────
    if diet is FoodType.NON_VEG:
        may_have_meat = facts.veg_kind in (VegKind.NON_VEG, VegKind.UNKNOWN)
        for restriction, meat in _RESTRICTED_MEAT.items():
            if restriction in guest.restrictions and meat in facts.meats:
                blocks.append(f"{dish_name} has {meat}")
        if Restriction.HALAL_ONLY in guest.restrictions:
            if Meat.PORK in facts.meats:
                blocks.append(f"{dish_name} has pork")
            elif may_have_meat and not facts.halal_stated:
                warnings.append(f"Halal not confirmed for {dish_name}")
        named_restrictions = set(guest.restrictions) & set(_RESTRICTED_MEAT)
        if named_restrictions and may_have_meat and not facts.meats:
            warnings.append(f"{dish_name}: the menu doesn't say which meat it is")

    # ── Allergies ─────────────────────────────────────────────────────────────────────
    for allergy in guest.allergies:
        if allergy in facts.allergens:
            blocks.append(f"{dish_name} mentions {allergy.replace('_', '/')}")
    if guest.other_allergy and mentions(dish_text, guest.other_allergy):
        blocks.append(f"{dish_name} may contain {guest.other_allergy}")

    return DishVerdict(blocks=blocks, warnings=warnings)
