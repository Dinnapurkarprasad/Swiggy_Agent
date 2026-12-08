"""Dish facts are read from menu text in code, and safety rules block or warn per guest."""

import pytest

from app.models.enums import Allergy, FoodType, Restriction
from app.planner.diet import check_dish
from app.planner.dish import Course, Meat, VegKind, analyze_dish
from tests.factories import guest


def facts(name: str, description: str | None = None, is_veg: bool | None = True, cat=None):  # type: ignore[no-untyped-def]
    return analyze_dish(name, description, is_veg, cat)


def verdict(name: str, description: str | None, is_veg: bool | None, g):  # type: ignore[no-untyped-def]
    return check_dish(name, f"{name}. {description or ''}", facts(name, description, is_veg), g)


# ── Dish facts ─────────────────────────────────────────────────────────────────────────


def test_missing_veg_flag_is_unknown_not_veg() -> None:
    assert facts("Schezwan noodles", "Spicy", is_veg=None).veg_kind is VegKind.UNKNOWN


def test_egg_and_meat_are_detected() -> None:
    assert facts("Egg biryani", "Two boiled eggs", is_veg=False).veg_kind is VegKind.EGG
    chicken = facts("Chicken dum biryani", "Basmati, chicken", is_veg=False)
    assert chicken.veg_kind is VegKind.NON_VEG
    assert chicken.meats == {Meat.CHICKEN}


def test_veg_flag_contradicted_by_text_is_unknown() -> None:
    assert facts("Chicken salad", is_veg=True).veg_kind is VegKind.UNKNOWN


def test_allergens_come_from_name_and_description() -> None:
    assert facts("Mirchi ka salan", "Contains peanuts and sesame").allergens == {Allergy.NUTS}
    assert facts("Butter naan", "Contains milk, gluten").allergens == {
        Allergy.DAIRY,
        Allergy.GLUTEN,
    }
    assert Allergy.SEAFOOD_SHELLFISH in facts("Prawn fry", is_veg=False).allergens


def test_whole_words_only() -> None:
    # "coconut" is not a nut, "hamburger" is not ham.
    assert Allergy.NUTS not in facts("Coconut chutney").allergens
    assert Meat.PORK not in facts("Hamburger", is_veg=False).meats


def test_jain_negations_are_not_mentions() -> None:
    plain = facts("Plain dosa", "Crisp rice crepe. No onion, no garlic")
    assert not plain.jain_unsafe and not plain.jain_stated
    stated = facts("Jain dal", "Jain: no onion, no garlic, no root vegetables")
    assert stated.jain_stated and not stated.jain_unsafe
    assert facts("Masala dosa", "With potato and onion masala").jain_unsafe


@pytest.mark.parametrize(
    ("name", "category", "course"),
    [
        ("Chicken dum biryani", "Biryani", Course.MAIN),
        ("Masala dosa", "Dosa", Course.MAIN),
        ("Paneer butter masala", "Curries", Course.GRAVY),
        ("Dal tadka", "Curries", Course.GRAVY),
        ("Butter naan", "Breads & Rice", Course.BREAD),
        ("Jeera rice", "Breads & Rice", Course.RICE),
        ("Raita", "Sides", Course.SIDE),
        ("Chicken 65", "Sides", Course.SIDE),
        ("Sev puri", "Chaat", Course.SIDE),
        ("Double ka meetha", "Desserts", Course.DESSERT),
        ("Filter coffee", "Rice & Sweets", Course.BEVERAGE),
        ("Pav bhaji", "Pav", Course.MAIN),
    ],
)
def test_course_classification(name: str, category: str, course: Course) -> None:
    assert facts(name, cat=category).course is course


def test_serves_is_parsed() -> None:
    assert facts("Family biryani", "Serves 3", is_veg=False).serves == 3
    assert facts("Veg biryani", "Serves 1").serves == 1


# ── Guest safety ───────────────────────────────────────────────────────────────────────


def test_veg_guests_never_get_unknown_non_veg_or_egg() -> None:
    veg = guest("g1", FoodType.PURE_VEG)
    assert not verdict("Schezwan noodles", "Spicy", None, veg).ok
    assert not verdict("Chicken momos", "Minced chicken", False, veg).ok
    assert not verdict("Egg biryani", "Two boiled eggs", False, veg).ok
    assert verdict("Egg biryani", "Two boiled eggs", False, guest("g2", FoodType.EGGETARIAN)).ok


def test_jain_blocks_onion_and_warns_when_not_stated() -> None:
    jain = guest("g1", FoodType.JAIN)
    assert not verdict("Masala dosa", "With potato and onion masala", True, jain).ok
    unstated = verdict("Plain dosa", "No onion, no garlic", True, jain)
    assert unstated.ok and unstated.warnings == ["Jain prep not confirmed for Plain dosa"]
    stated = verdict("Jain pav bhaji", "Jain: no onion, no garlic, no potato", True, jain)
    assert stated.ok and not stated.warnings


def test_vegan_blocks_dairy() -> None:
    vegan = guest("g1", FoodType.VEGAN)
    assert not verdict("Paneer momos", "Contains milk", True, vegan).ok
    assert verdict("Idli", "Steamed rice cakes", True, vegan).warnings


def test_halal_blocks_pork_and_warns_on_other_meat() -> None:
    halal = guest("g1", restrictions=[Restriction.HALAL_ONLY])
    assert not verdict("Pork ribs", None, False, halal).ok
    chicken = verdict("Chicken 65", "Spicy fried chicken", False, halal)
    assert chicken.ok and chicken.warnings == ["Halal not confirmed for Chicken 65"]
    assert not verdict("Veg biryani", None, True, halal).warnings  # veg needs no halal


def test_meat_restrictions() -> None:
    no_seafood = guest("g1", restrictions=[Restriction.NO_SEAFOOD])
    assert not verdict("Fish curry", None, False, no_seafood).ok
    assert verdict("Chicken curry", None, False, no_seafood).ok
    unknown_meat = verdict("Meat platter", None, False, no_seafood)
    assert unknown_meat.ok and unknown_meat.warnings


def test_allergies_block() -> None:
    nuts = guest("g1", allergies=[Allergy.NUTS])
    assert not verdict("Mirchi ka salan", "Contains peanuts", True, nuts).ok
    assert verdict("Raita", "Contains milk", True, nuts).ok


def test_other_allergy_free_text_blocks_when_mentioned() -> None:
    g = guest("g1", other_allergy="mushroom")
    assert not verdict("Mushroom masala", None, True, g).ok
    assert verdict("Dal tadka", None, True, g).ok
