"""An offline stand-in for the LLM planner, for local demos without an API key.

Selected with LLM_PROVIDER=offline. It implements the same PlanGenerator contract as the
LLM: it reads the same PlannerInput (guests by id, trimmed menus where `ok_for` was worked
out in code) and returns PlanDrafts. It picks dishes with simple scoring rules instead of
a model, so everything after it (validation, pricing, the ₹1000 split, approval, ordering)
runs exactly as it does with Gemini.

How it picks, for each plan:
1. Guests with the fewest safe mains go first, so nobody is left without food.
2. Each guest gets the main (course "main" or "gravy") from their `ok_for` that fits them
   best: their favourite dish, their cuisines, non-veg for non-veg eaters, not spicy for
   mild guests. Dishes and restaurants already in the plan get a bonus, so guests share
   dishes and the plan needs fewer deliveries.
3. One dessert is added for guests who asked for dessert, from a restaurant already used.
Plans differ by which restaurant they lean on first; the last ones skip the "fewer
deliveries" bonus for more variety. If the host's feedback mentions "cheap" or "budget",
cheaper dishes win.
"""

from app.planner.catalog import CUISINE_SEARCH
from app.planner.dish import Course, VegKind
from app.planner.schema import (
    DraftItem,
    DraftRestaurant,
    GuestBrief,
    MenuBrief,
    PlanDraft,
    PlanDrafts,
    PlannerInput,
    RestaurantBrief,
)

MAIN_LIKE = (Course.MAIN, Course.GRAVY)
LABELS = ("Top pick", "Balanced", "Max variety")
MAX_PLANS = 3

SAME_RESTAURANT_BONUS = 3.5  # fewer deliveries, fewer fees
SAME_DISH_BONUS = 0.5
LEAN_ON_BONUS = 2.5  # the restaurant this plan variant leans on

Pick = tuple[RestaurantBrief, MenuBrief]


def _wants_cheaper(planner_input: PlannerInput) -> bool:
    feedback = (planner_input.host_feedback or "").lower()
    return any(word in feedback for word in ("cheap", "budget", "less money", "lower cost"))


def _fit(guest: GuestBrief, restaurant: RestaurantBrief, dish: MenuBrief) -> float:
    """How well a safe dish suits this guest (safety itself was decided in code)."""
    score = 0.0
    name = dish.name.lower()
    fav = (guest.fav_dish or "").lower()
    if any(len(word) >= 3 and word in name for word in fav.split()):
        score += 3
    served = " | ".join(c.lower() for c in restaurant.cuisines)
    for cuisine, (_, words) in CUISINE_SEARCH.items():
        if cuisine.value in guest.cuisines and any(w in served for w in words):
            score += 1
            break
    if guest.diet == "non_veg" and dish.veg is VegKind.NON_VEG:
        score += 1
    if guest.spice == "mild" and "spicy" in dish.tags:
        score -= 1
    if "bestseller" in dish.tags:
        score += 0.3
    return score


def _score(
    pick: Pick,
    guest: GuestBrief,
    picked: dict[str, dict[str, list[str]]],
    lean_on: str,
    share: bool,
    cheaper: bool,
    rank: dict[str, int],
) -> tuple[float, int, int, int, str]:
    """Lower sorts first: best fit, then cheaper (if asked), single-serve main, rank."""
    r, m = pick
    value = _fit(guest, r, m)
    if share and r.id in picked:
        value += SAME_RESTAURANT_BONUS
        if m.id in picked[r.id]:
            value += SAME_DISH_BONUS
    if r.id == lean_on:
        value += LEAN_ON_BONUS
    price = m.price_rs if cheaper else 0
    return (-value, price, MAIN_LIKE.index(m.course), rank[r.id], m.id)


def _plan(
    planner_input: PlannerInput, lean_on: str, share: bool, cheaper: bool
) -> dict[str, dict[str, list[str]]] | None:
    """restaurant id → dish id → guest ids, or None if some guest can't be fed."""
    restaurants = planner_input.restaurants
    rank = {r.id: i for i, r in enumerate(restaurants)}
    options: dict[str, list[Pick]] = {
        g.id: [
            (r, m)
            for r in restaurants
            for m in r.menu
            if m.course in MAIN_LIKE and g.id in m.ok_for
        ]
        for g in planner_input.guests
    }
    picked: dict[str, dict[str, list[str]]] = {}

    for guest in sorted(planner_input.guests, key=lambda g: (len(options[g.id]), g.id)):
        if not options[guest.id]:
            return None
        restaurant, dish = min(
            options[guest.id],
            key=lambda pick, g=guest: _score(pick, g, picked, lean_on, share, cheaper, rank),
        )
        picked.setdefault(restaurant.id, {}).setdefault(dish.id, []).append(guest.id)

    dessert_guests = {g.id for g in planner_input.guests if g.dessert}
    for r in restaurants:
        if r.id not in picked or not dessert_guests:
            continue
        dessert = next(
            (m for m in r.menu if m.course is Course.DESSERT and dessert_guests & set(m.ok_for)),
            None,
        )
        if dessert:
            picked[r.id][dessert.id] = [g for g in dessert.ok_for if g in dessert_guests]
            break
    return picked


class OfflinePlanGenerator:
    """PlanGenerator without an LLM. Deterministic: the same input gives the same plans."""

    async def __call__(self, planner_input: PlannerInput) -> PlanDrafts:
        cheaper = _wants_cheaper(planner_input)
        ids = [r.id for r in planner_input.restaurants]
        variants = [(rid, True) for rid in ids] + [(rid, False) for rid in ids]

        drafts: list[PlanDraft] = []
        seen: set[str] = set()
        for lean_on, share in variants:
            if len(drafts) >= MAX_PLANS:
                break
            picked = _plan(planner_input, lean_on, share, cheaper)
            if not picked:
                continue
            key = repr(sorted((rid, sorted(dishes)) for rid, dishes in picked.items()))
            if key in seen:
                continue
            seen.add(key)
            drafts.append(
                PlanDraft(
                    label=LABELS[len(drafts)],
                    restaurants=[
                        DraftRestaurant(
                            restaurant_id=rid,
                            items=[
                                DraftItem(menu_item_id=mid, for_guests=gids)
                                for mid, gids in dishes.items()
                            ],
                        )
                        for rid, dishes in picked.items()
                    ],
                )
            )

        if not drafts:
            raise ValueError("No combination of these menus covers every guest")
        return PlanDrafts(plans=drafts)
