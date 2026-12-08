"""Filtering and sorting of restaurants and menus, done in Python (never by the LLM).

The agent pulls raw Swiggy results into a Catalog, then this module decides:
- which search queries to run for this party (from cuisines, favourite dishes, Jain guests);
- which restaurants to keep (OPEN only, best match first);
- which dishes each guest may eat (diet.check_dish);
- what trimmed menu the LLM sees (in stock, safe for someone, sorted, capped).

Keeping this in code means the same party always gets the same shortlist, the LLM can't
"forget" an allergy while filtering, and every rule has a unit test.
"""

from collections.abc import Iterable

from pydantic import BaseModel

from app.models.enums import Cuisine, FoodType
from app.planner.diet import check_dish
from app.planner.dish import MAIN_COURSES, Course, DishFacts, analyze_dish
from app.planner.guests import GuestProfile
from app.planner.schema import GuestBrief, MenuBrief, RestaurantBrief
from app.swiggy.models import Coupon, MenuItem, Restaurant

MAX_QUERIES = 8
MAX_RESTAURANTS_TO_FETCH = 6  # menus fetched (each menu = 1+ Swiggy calls)
MAX_RESTAURANTS_FOR_LLM = 5
MAX_ITEMS_PER_RESTAURANT = 20  # keeps the prompt small (Gemini free tier)

# Party cuisine → (search query, words that match a restaurant's cuisine list).
CUISINE_SEARCH: dict[Cuisine, tuple[str, tuple[str, ...]]] = {
    Cuisine.NORTH_INDIAN: ("north indian", ("north indian", "punjabi")),
    Cuisine.SOUTH_INDIAN: ("south indian", ("south indian",)),
    Cuisine.BIRYANI_MUGHLAI: ("biryani", ("biryani", "mughlai")),
    Cuisine.TANDOOR_KEBABS: ("kebab", ("kebabs", "tandoor", "barbecue")),
    Cuisine.STREET_FOOD_CHAAT: ("chaat", ("chaat", "street food")),
    Cuisine.THALI: ("thali", ("thali",)),
    Cuisine.CHINESE: ("chinese", ("chinese", "indo-chinese")),
    Cuisine.THAI: ("thai", ("thai",)),
    Cuisine.JAPANESE: ("japanese", ("japanese", "sushi")),
    Cuisine.PIZZA_ITALIAN: ("pizza", ("pizza", "italian")),
    Cuisine.BURGERS_FAST_FOOD: ("burger", ("burgers", "fast food", "american")),
    Cuisine.CONTINENTAL: ("continental", ("continental",)),
    Cuisine.MEXICAN: ("mexican", ("mexican",)),
    Cuisine.MIDDLE_EASTERN: ("shawarma", ("middle eastern", "lebanese", "arabian")),
    Cuisine.HEALTHY_SALADS: ("salad", ("healthy food", "salads")),
}
FALLBACK_QUERIES = ("biryani", "north indian", "south indian")

_COURSE_ORDER = list(Course)  # main, gravy, rice, bread, side, dessert, beverage


class RestaurantOption(BaseModel):
    id: str
    name: str
    cuisines: list[str] = []
    avg_rating: float | None = None
    delivery_time_minutes: int | None = None
    distance_km: float | None = None
    pure_veg: bool | None = None

    @classmethod
    def from_swiggy(cls, r: Restaurant) -> "RestaurantOption":
        return cls(
            id=r.id,
            name=r.name,
            cuisines=r.cuisines,
            avg_rating=r.avg_rating,
            delivery_time_minutes=r.delivery_time_minutes,
            distance_km=r.distance_km,
            pure_veg=r.veg,
        )


class CatalogItem(BaseModel):
    id: str
    name: str
    description: str | None = None
    category: str | None = None
    price_paise: int | None = None
    is_veg: bool | None = None
    in_stock: bool = False
    is_bestseller: bool = False
    has_variants: bool = False
    facts: DishFacts

    @property
    def text(self) -> str:
        return f"{self.name}. {self.description or ''}"

    @property
    def orderable(self) -> bool:
        """In stock, priced, and addable without variants (MVP cart has no variants)."""
        return self.in_stock and self.price_paise is not None and not self.has_variants

    @classmethod
    def from_swiggy(cls, item: MenuItem) -> "CatalogItem":
        return cls(
            id=item.id,
            name=item.name,
            description=item.description,
            category=item.category,
            price_paise=item.price_paise,
            is_veg=item.is_veg,
            in_stock=item.in_stock,
            is_bestseller=item.is_bestseller,
            has_variants=item.has_variants,
            facts=analyze_dish(item.name, item.description, item.is_veg, item.category),
        )


class CouponInfo(BaseModel):
    code: str
    title: str | None = None

    @classmethod
    def from_swiggy(cls, coupon: Coupon) -> "CouponInfo":
        return cls(code=coupon.code, title=coupon.title)


class RestaurantCatalog(BaseModel):
    """Everything we know about one restaurant. The full menu (out-of-stock dishes too) is
    kept so validate_plans can tell "doesn't exist" from "out of stock"."""

    restaurant: RestaurantOption
    items: dict[str, CatalogItem]
    coupons: list[CouponInfo] = []


# ── Which searches to run ────────────────────────────────────────────────────────────────


def search_queries(guests: Iterable[GuestProfile]) -> list[str]:
    """Queries in priority order: most-wanted cuisines, then favourite dishes, then Jain."""
    guests = list(guests)
    wanted: dict[Cuisine, int] = {}
    for g in guests:
        for c in g.cuisines:
            if c in CUISINE_SEARCH:
                wanted[c] = wanted.get(c, 0) + 1
    # Most guests first; ties keep the enum order so the result is stable.
    cuisines = sorted(wanted, key=lambda c: (-wanted[c], list(Cuisine).index(c)))
    queries = [CUISINE_SEARCH[c][0] for c in cuisines]
    queries += [g.fav_dish.strip().lower() for g in guests if g.fav_dish and g.fav_dish.strip()]
    if any(g.food_type is FoodType.JAIN for g in guests):
        queries.append("jain")
    if not wanted:
        queries += FALLBACK_QUERIES
    return list(dict.fromkeys(queries))[:MAX_QUERIES]  # dedupe, keep order


# ── Which restaurants to keep ────────────────────────────────────────────────────────────


def cuisine_matches(restaurant: RestaurantOption, guests: Iterable[GuestProfile]) -> int:
    """How many guests asked for a cuisine this restaurant serves."""
    cuisines = " | ".join(c.lower() for c in restaurant.cuisines)
    return sum(
        1
        for g in guests
        if any(
            word in cuisines
            for c in g.cuisines
            if c in CUISINE_SEARCH
            for word in CUISINE_SEARCH[c][1]
        )
    )


def shortlist_restaurants(
    found: Iterable[Restaurant], guests: list[GuestProfile], limit: int = MAX_RESTAURANTS_TO_FETCH
) -> list[RestaurantOption]:
    """OPEN only, deduped, sorted by cuisine match, rating, then delivery time."""
    unique: dict[str, Restaurant] = {}
    for r in found:
        if r.is_open and r.id not in unique:
            unique[r.id] = r
    options = [RestaurantOption.from_swiggy(r) for r in unique.values()]
    options.sort(
        key=lambda r: (
            -cuisine_matches(r, guests),
            -(r.avg_rating or 0),
            r.delivery_time_minutes or 999,
            r.id,
        )
    )
    return options[:limit]


# ── Who can eat what ─────────────────────────────────────────────────────────────────────


def guests_who_can_eat(item: CatalogItem, guests: Iterable[GuestProfile]) -> list[str]:
    return [g.id for g in guests if check_dish(item.name, item.text, item.facts, g).ok]


def covered_guests(catalog: RestaurantCatalog, guests: list[GuestProfile]) -> set[str]:
    """Guests who have at least one orderable main they can eat here."""
    covered: set[str] = set()
    for item in catalog.items.values():
        if item.orderable and item.facts.course in MAIN_COURSES:
            covered.update(guests_who_can_eat(item, guests))
    return covered


def rank_catalogs(
    catalogs: Iterable[RestaurantCatalog],
    guests: list[GuestProfile],
    limit: int = MAX_RESTAURANTS_FOR_LLM,
) -> list[RestaurantCatalog]:
    """Drop restaurants that can feed nobody; best coverage and cuisine match first."""
    useful = [(c, len(covered_guests(c, guests))) for c in catalogs]
    useful = [(c, n) for c, n in useful if n > 0]
    useful.sort(
        key=lambda pair: (
            -pair[1],
            -cuisine_matches(pair[0].restaurant, guests),
            -(pair[0].restaurant.avg_rating or 0),
            pair[0].restaurant.delivery_time_minutes or 999,
            pair[0].restaurant.id,
        )
    )
    return [c for c, _ in useful[:limit]]


# ── The trimmed view the LLM gets ────────────────────────────────────────────────────────


def _tags(item: CatalogItem) -> list[str]:
    tags = []
    if item.is_bestseller:
        tags.append("bestseller")
    if item.facts.spicy:
        tags.append("spicy")
    if item.facts.jain_stated:
        tags.append("jain")
    if item.facts.halal_stated:
        tags.append("halal")
    if item.facts.serves > 1:
        tags.append(f"serves {item.facts.serves}")
    return tags


def menu_for_llm(
    catalog: RestaurantCatalog, guests: list[GuestProfile], limit: int = MAX_ITEMS_PER_RESTAURANT
) -> list[MenuBrief]:
    """Orderable dishes that at least one guest can eat, sorted by course, bestseller, price.

    Desserts and drinks are only offered when some guest asked for them.
    """
    want_dessert = any(g.dessert for g in guests)
    want_drink = any(g.wants_beverage for g in guests)
    briefs: list[tuple[CatalogItem, list[str]]] = []
    for item in catalog.items.values():
        if not item.orderable:
            continue
        if item.facts.course is Course.DESSERT and not want_dessert:
            continue
        if item.facts.course is Course.BEVERAGE and not want_drink:
            continue
        ok_for = guests_who_can_eat(item, guests)
        if ok_for:
            briefs.append((item, ok_for))

    briefs.sort(
        key=lambda pair: (
            _COURSE_ORDER.index(pair[0].facts.course),
            not pair[0].is_bestseller,
            pair[0].price_paise or 0,
            pair[0].id,
        )
    )
    return [
        MenuBrief(
            id=item.id,
            name=item.name,
            price_rs=round((item.price_paise or 0) / 100),
            course=item.facts.course,
            veg=item.facts.veg_kind,
            tags=_tags(item),
            ok_for=ok_for,
        )
        for item, ok_for in briefs[:limit]
    ]


def restaurant_for_llm(catalog: RestaurantCatalog, guests: list[GuestProfile]) -> RestaurantBrief:
    r = catalog.restaurant
    return RestaurantBrief(
        id=r.id,
        name=r.name,
        cuisines=r.cuisines,
        rating=r.avg_rating,
        eta_min=r.delivery_time_minutes,
        coupons=[c.title or c.code for c in catalog.coupons],
        menu=menu_for_llm(catalog, guests),
    )


def guest_for_llm(g: GuestProfile) -> GuestBrief:
    """No name: the LLM only needs the constraints."""
    return GuestBrief(
        id=g.id,
        people=g.headcount,
        diet=g.food_type,
        restrictions=list(g.restrictions),
        allergies=list(g.allergies),
        other_allergy=g.other_allergy,
        spice=g.spice,
        cuisines=list(g.cuisines),
        fav_dish=g.fav_dish,
        hunger=g.hunger,
        dessert=g.dessert,
        beverage=g.beverage,
    )
