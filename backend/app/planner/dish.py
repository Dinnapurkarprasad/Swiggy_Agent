"""Read facts about a dish from its Swiggy menu entry, in plain Python.

Swiggy menus give us a name, a free-text description, a category title and an isVeg flag
that is sometimes missing. There are no allergen, Jain or halal fields. So we read the text
for keywords, and we are deliberately conservative:

- A missing veg flag is UNKNOWN, never veg.
- A keyword hit blocks the dish for a guest with that allergy or diet ("contains milk" →
  dairy). No hit does NOT prove the dish is safe; diet.py turns that into a warning.
- Jain or halal counts as confirmed only when the restaurant writes it ("Jain: ...").

Everything here is deterministic and unit-tested. The LLM never decides what a dish
contains.
"""

import math
import re
from enum import StrEnum

from pydantic import BaseModel

from app.models.enums import Allergy


class VegKind(StrEnum):
    VEG = "veg"
    EGG = "egg"  # vegetarian + egg (Swiggy marks these non-veg)
    NON_VEG = "non_veg"
    UNKNOWN = "unknown"  # Swiggy didn't send isVeg


class Course(StrEnum):
    """What role a dish plays in the meal. Drives coverage checks and quantity rules."""

    MAIN = "main"  # a single-serve main: biryani, dosa, momos, pav bhaji, noodles, pizza
    GRAVY = "gravy"  # a shared curry or dal, eaten with bread or rice
    RICE = "rice"  # plain or flavoured rice to go with gravy
    BREAD = "bread"  # roti, naan, paratha
    SIDE = "side"  # starters, chaat, raita, salan
    DESSERT = "dessert"
    BEVERAGE = "beverage"


# Courses that count as "a main" when we check every guest is covered.
MAIN_COURSES = frozenset({Course.MAIN, Course.GRAVY})


class Meat(StrEnum):
    CHICKEN = "chicken"
    MUTTON = "mutton"
    BEEF = "beef"
    PORK = "pork"
    SEAFOOD = "seafood"


class DishFacts(BaseModel):
    veg_kind: VegKind
    course: Course
    meats: set[Meat] = set()
    allergens: set[Allergy] = set()  # allergens the text mentions
    jain_stated: bool = False  # the restaurant says it's Jain
    jain_unsafe: bool = False  # mentions onion, garlic, potato or another root vegetable
    vegan_stated: bool = False
    halal_stated: bool = False
    spicy: bool = False
    serves: int = 1  # "Serves 2" in the description; 1 if not stated


def _words(*words: str) -> re.Pattern[str]:
    """Whole-word match, so "nut" doesn't hit "coconut" and "ham" doesn't hit "hamburger"."""
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.IGNORECASE)


_MEAT_PATTERNS: dict[Meat, re.Pattern[str]] = {
    Meat.CHICKEN: _words("chicken", "murgh", "murg"),
    Meat.MUTTON: _words("mutton", "lamb", "goat", "gosht", "keema"),
    Meat.BEEF: _words("beef", "buff", "veal"),
    Meat.PORK: _words("pork", "bacon", "ham", "pepperoni", "sausages?"),
    Meat.SEAFOOD: _words(
        "fish",
        "prawns?",
        "shrimps?",
        "crabs?",
        "lobsters?",
        "squid",
        "calamari",
        "seafood",
        "pomfret",
        "surmai",
        "tuna",
        "salmon",
    ),
}
_EGG = _words("eggs?", "omelet(?:te)?", "anda")

_ALLERGEN_PATTERNS: dict[Allergy, re.Pattern[str]] = {
    Allergy.NUTS: _words(
        "nuts?",
        "peanuts?",
        "cashews?",
        "almonds?",
        "pistachios?",
        "pista",
        "walnuts?",
        "hazelnuts?",
        "kaju",
        "badam",
    ),
    Allergy.DAIRY: _words(
        "milk",
        "paneer",
        "cheese",
        "butter",
        "ghee",
        "cream",
        "curd",
        "yog(?:h)?urt",
        "dahi",
        "raita",
        "lassi",
        "buttermilk",
        "chaas",
        "khoa",
        "mawa",
        "malai",
        "makhani",
    ),
    Allergy.GLUTEN: _words(
        "wheat",
        "gluten",
        "maida",
        "naan",
        "roti",
        "paratha",
        "kulcha",
        "chapati",
        "bread",
        "buns?",
        "pav",
        "pasta",
        "pizza",
        "noodles",
        "momos?",
        "semolina",
        "rava",
        "suji",
        "sooji",
        "puri",
        "barley",
        "soy",
    ),
    Allergy.SEAFOOD_SHELLFISH: _MEAT_PATTERNS[Meat.SEAFOOD],
}

# Jain food has no onion, garlic or root vegetables. "No onion, no garlic" must not count
# as a mention, so negated phrases are removed before we look.
_JAIN_FORBIDDEN = _words(
    "onions?",
    "garlic",
    "potato(?:es)?",
    "aloo",
    "carrots?",
    "beetroot",
    "radish",
    "ginger",
    "root vegetables?",
)
_NEGATED = re.compile(
    r"\b(?:no|without|zero)\s+(?:onions?|garlic|potato(?:es)?|aloo|root vegetables?)"
    r"(?:\s*(?:,|and|or)\s*(?:no\s+)?(?:onions?|garlic|potato(?:es)?|aloo|root vegetables?))*",
    re.IGNORECASE,
)
_JAIN = _words("jain")
_VEGAN = _words("vegan")
_HALAL = _words("halal")
_SPICY = _words("spicy", "schezwan", "szechuan", "chilli", "chili", "mirchi", "65")
_SERVES = re.compile(r"\bserves\s+(\d+)", re.IGNORECASE)

# Course keywords, checked on the dish name first, then on its category title.
_COURSE_BY_NAME: list[tuple[Course, re.Pattern[str]]] = [
    (
        Course.BEVERAGE,
        _words(
            "coffee",
            "tea",
            "chai",
            "lassi",
            "juice",
            "shake",
            "soda",
            "cola",
            "coke",
            "buttermilk",
            "chaas",
            "mocktail",
            "lemonade",
            "drink",
        ),
    ),
    (
        Course.DESSERT,
        _words(
            "meetha",
            "kesari",
            "halwa",
            "gulab",
            "jamun",
            "kheer",
            "ice cream",
            "brownie",
            "rasmalai",
            "payasam",
            "kulfi",
            "dessert",
        ),
    ),
    (Course.MAIN, _words("dosa", "biryani", "pulao biryani", "thali", "pizza", "burger")),
    (Course.BREAD, _words("roti", "naan", "paratha", "kulcha", "chapati", "phulka")),
    (Course.RICE, _words("rice", "pulao")),
    (
        Course.GRAVY,
        _words(
            "dal",
            "curry",
            "masala",
            "korma",
            "makhani",
            "gravy",
            "butter chicken",
            "kadai",
        ),
    ),
    (Course.SIDE, _words("raita", "salan", "papad", "salad", "chutney", "65", "fries")),
]
_COURSE_BY_CATEGORY: list[tuple[Course, re.Pattern[str]]] = [
    (Course.BEVERAGE, _words("beverages?", "drinks?")),
    (Course.DESSERT, _words("desserts?", "sweets?")),
    (Course.BREAD, _words("breads?")),
    (Course.GRAVY, _words("curries", "curry", "gravy", "dal")),
    (Course.SIDE, _words("sides?", "starters?", "appetizers?", "chaat", "accompaniments?")),
]


def classify_course(name: str, category: str | None) -> Course:
    for course, pattern in _COURSE_BY_NAME:
        if pattern.search(name):
            return course
    for course, pattern in _COURSE_BY_CATEGORY:
        if category and pattern.search(category):
            return course
    return Course.MAIN


def analyze_dish(
    name: str, description: str | None, is_veg: bool | None, category: str | None = None
) -> DishFacts:
    text = f"{name}. {description or ''}"
    meats = {meat for meat, pattern in _MEAT_PATTERNS.items() if pattern.search(text)}
    has_egg = bool(_EGG.search(text))

    if is_veg is None:
        veg_kind = VegKind.UNKNOWN
    elif is_veg and not meats and not has_egg:
        veg_kind = VegKind.VEG
    elif not meats and has_egg:
        veg_kind = VegKind.EGG
    elif is_veg and meats:
        # The flag and the text disagree: trust the stricter reading.
        veg_kind = VegKind.UNKNOWN
    else:
        veg_kind = VegKind.NON_VEG

    serves_match = _SERVES.search(text)
    return DishFacts(
        veg_kind=veg_kind,
        course=classify_course(name, category),
        meats=meats,
        allergens={a for a, pattern in _ALLERGEN_PATTERNS.items() if pattern.search(text)},
        jain_stated=bool(_JAIN.search(text)),
        jain_unsafe=bool(_JAIN_FORBIDDEN.search(_NEGATED.sub(" ", text))),
        vegan_stated=bool(_VEGAN.search(text)),
        halal_stated=bool(_HALAL.search(text)),
        spicy=bool(_SPICY.search(text)),
        serves=max(1, int(serves_match.group(1))) if serves_match else 1,
    )


def mentions(text: str, free_text: str) -> bool:
    """Does the dish text mention any real word (4+ letters) of a guest's free-text allergy?

    "Other allergy: mushroom" → blocks "Mushroom masala". Short or vague notes can't be
    checked, which is why other allergies also always produce a warning.
    """
    words = [w for w in re.findall(r"[a-zA-Z]+", free_text) if len(w) >= 4]
    return any(re.search(rf"\b{re.escape(w)}", text, re.IGNORECASE) for w in words)


def portions_per_unit(facts: DishFacts) -> float:
    """How many regular eaters one unit of this dish feeds (PRD §7 quantity rules)."""
    return {
        Course.GRAVY: 3.0,  # 1 gravy per 3 people
        Course.RICE: 3.5,  # 1 rice per 3-4 people
        Course.BREAD: 0.4,  # 2-3 breads per person → 2.5 per person
        Course.SIDE: 4.0,  # one side shared by 4
        Course.DESSERT: 1.0,
        Course.BEVERAGE: 1.0,
        Course.MAIN: float(facts.serves),  # single-serve mains: "Serves 2" feeds 2
    }[facts.course]


def units_needed(portions: float, facts: DishFacts) -> int:
    """Round up to whole units, at least 1. Rounded to 2 decimals first so float noise
    (2.4000000001) doesn't add a unit."""
    return max(1, math.ceil(round(portions / portions_per_unit(facts), 2)))
