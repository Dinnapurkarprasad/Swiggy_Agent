"""Turn an LLM draft into a priced Plan, using the live Swiggy cart. All code, no LLM.

For each restaurant in the draft:
1. quantities.py decides how many of each dish.
2. split_into_orders() packs the units into orders that fit under the ₹1000 cap
   (first-fit decreasing on item prices). Fees and taxes aren't known until the cart prices
   the order, so we pack to a lower item budget and shrink it if a cart still comes out
   over the cap.
3. price_order() builds the order in the real cart (flush first: one restaurant per cart),
   tries the coupons Swiggy says apply, keeps the best confirmed discount, and reads the
   final to_pay. Savings come only from what the cart confirmed.

Pricing leaves the cart empty. It never places an order.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.models.enums import FoodType, SpiceLevel
from app.planner.catalog import CatalogItem, RestaurantCatalog
from app.planner.guests import GuestProfile
from app.planner.quantities import DishLine, plan_quantities
from app.planner.schema import Plan, PlanDraft, PlannedItem, PlannedOrder
from app.planner.validate import ORDER_CAP_PAISE
from app.swiggy.client import SwiggyClient, SwiggyToolError
from app.swiggy.models import Cart, CartItemInput

FIRST_ITEM_BUDGET_PAISE = 850_00  # leaves ~₹150 for delivery, packaging and taxes
ITEM_BUDGET_STEP_PAISE = 100_00
MIN_ITEM_BUDGET_PAISE = 450_00
MAX_COUPON_TRIES = 3


class PlanBuildError(Exception):
    """The draft can't be turned into orders (closed restaurant, can't fit the cap...)."""


@dataclass
class _Line:
    item: CatalogItem
    qty: int
    for_guests: list[str] = field(default_factory=list)


@dataclass
class PricedCart:
    item_total_paise: int
    delivery_paise: int
    packaging_paise: int
    taxes_paise: int
    discount_paise: int
    to_pay_paise: int
    coupon_code: str | None

    @classmethod
    def from_cart(cls, cart: Cart) -> "PricedCart":
        p = cart.pricing
        confirmed = cart.coupon_is_applied
        return cls(
            item_total_paise=p.item_total_paise,
            delivery_paise=p.delivery_paise,
            packaging_paise=p.packaging_paise,
            taxes_paise=p.taxes_paise,
            discount_paise=cart.offers.coupon_discount_paise if confirmed else 0,
            to_pay_paise=p.to_pay_paise,
            coupon_code=cart.offers.coupon_applied if confirmed else None,
        )


# ── Splitting under the cap ──────────────────────────────────────────────────────────────


def split_into_orders(lines: Sequence[_Line], item_budget_paise: int) -> list[list[_Line]]:
    """Pack dish units into as few orders as possible, each with item total ≤ budget.

    First-fit decreasing: place the priciest units first, each into the first order that
    still has room. The same dish can be split across orders (3 biryanis + 2 biryanis).
    """
    units = sorted(
        ((line, line.item.price_paise or 0) for line in lines for _ in range(line.qty)),
        key=lambda u: (-u[1], u[0].item.id),
    )
    totals: list[int] = []  # item total per order
    orders: list[dict[str, _Line]] = []  # menu_item_id → line, per order
    for line, price in units:
        if price > item_budget_paise:
            raise PlanBuildError(f"{line.item.name} alone is over the per-order budget")
        index = next((i for i, t in enumerate(totals) if t + price <= item_budget_paise), None)
        if index is None:
            totals.append(0)
            orders.append({})
            index = len(orders) - 1
        existing = orders[index].get(line.item.id)
        if existing is None:
            orders[index][line.item.id] = _Line(line.item, 1, line.for_guests)
        else:
            existing.qty += 1
        totals[index] += price
    return [list(contents.values()) for contents in orders]


# ── Pricing in the live cart ─────────────────────────────────────────────────────────────


async def price_order(
    swiggy: SwiggyClient, restaurant: RestaurantCatalog, lines: Sequence[_Line], address_id: str
) -> PricedCart:
    r = restaurant.restaurant
    cart_items = [CartItemInput(menu_item_id=line.item.id, quantity=line.qty) for line in lines]
    try:
        await swiggy.flush_food_cart()
        cart = await swiggy.update_food_cart(r.id, cart_items, address_id, restaurant_name=r.name)
        best = PricedCart.from_cart(cart)
        coupons = await swiggy.fetch_food_coupons(r.id, address_id)
        tried: list[str] = []
        last_applied: str | None = None
        for coupon in [c for c in coupons if c.applicable][:MAX_COUPON_TRIES]:
            cart = await swiggy.apply_food_coupon(coupon.code, address_id)
            last_applied = coupon.code
            tried.append(coupon.code)
            priced = PricedCart.from_cart(cart)
            if priced.discount_paise > best.discount_paise:
                best = priced
        if best.coupon_code and last_applied != best.coupon_code:
            # Applying another coupon replaced the best one; put it back and re-read.
            best = PricedCart.from_cart(
                await swiggy.apply_food_coupon(best.coupon_code, address_id)
            )
        elif not best.coupon_code and tried:
            # A coupon that gave nothing may still sit on the cart; read the cart as it is.
            best = PricedCart.from_cart(await swiggy.get_food_cart(address_id, r.name))
        return best
    except SwiggyToolError as exc:
        raise PlanBuildError(f"Couldn't price the order at {r.name}: {exc.message}") from exc
    finally:
        await swiggy.flush_food_cart()


def note_for_restaurant(guest_ids: set[str], guests: Sequence[GuestProfile]) -> str | None:
    """Cooking notes from guests' needs, written by code (sent with place_food_order)."""
    eaters = [g for g in guests if g.id in guest_ids]
    notes = []
    if any(g.food_type is FoodType.JAIN for g in eaters):
        notes.append("Jain guests: no onion, no garlic, no root vegetables please")
    mild = sum(1 for g in eaters if g.spice is SpiceLevel.MILD)
    if eaters and mild * 2 > len(eaters):
        notes.append("Please keep it mild")
    return ". ".join(notes) or None


# ── Whole plan ───────────────────────────────────────────────────────────────────────────


def _merge_lines(
    draft: PlanDraft, catalogs: dict[str, RestaurantCatalog]
) -> dict[str, list[_Line]]:
    """restaurant id → lines, merging repeated restaurants and dishes from the draft."""
    merged: dict[str, dict[str, _Line]] = {}
    for picked in draft.restaurants:
        catalog = catalogs[picked.restaurant_id]
        lines = merged.setdefault(picked.restaurant_id, {})
        for d in picked.items:
            line = lines.setdefault(d.menu_item_id, _Line(catalog.items[d.menu_item_id], 0))
            line.for_guests = list(dict.fromkeys([*line.for_guests, *d.for_guests]))
    return {rid: list(lines.values()) for rid, lines in merged.items()}


async def build_plan(
    draft: PlanDraft,
    catalogs: dict[str, RestaurantCatalog],
    guests: list[GuestProfile],
    swiggy: SwiggyClient,
    address_id: str,
    *,
    warnings: list[str],
    compromises: list[str],
    budget_per_person_paise: int | None = None,
    price_cache: dict[tuple[str, tuple[tuple[str, int], ...]], PricedCart] | None = None,
) -> Plan:
    """Price a draft that already passed check_draft(). Raises PlanBuildError."""
    by_restaurant = _merge_lines(draft, catalogs)

    all_lines = [
        DishLine(key=f"{rid}/{line.item.id}", facts=line.item.facts, for_guests=line.for_guests)
        for rid, lines in by_restaurant.items()
        for line in lines
    ]
    qty = plan_quantities(all_lines, guests)
    for rid, lines in by_restaurant.items():
        for line in lines:
            line.qty = qty[f"{rid}/{line.item.id}"]

    cache = price_cache if price_cache is not None else {}
    orders: list[PlannedOrder] = []
    for rid, lines in by_restaurant.items():
        catalog = catalogs[rid]
        budget = FIRST_ITEM_BUDGET_PAISE
        while True:
            groups = split_into_orders(lines, budget)
            priced: list[PricedCart] = []
            for group in groups:
                key = (rid, tuple(sorted((line.item.id, line.qty) for line in group)))
                if key not in cache:
                    cache[key] = await price_order(swiggy, catalog, group, address_id)
                priced.append(cache[key])
            if all(p.to_pay_paise <= ORDER_CAP_PAISE for p in priced):
                break
            budget -= ITEM_BUDGET_STEP_PAISE
            if budget < MIN_ITEM_BUDGET_PAISE:
                raise PlanBuildError(
                    f"Couldn't fit the order at {catalog.restaurant.name} under ₹1000"
                )

        for group, price in zip(groups, priced, strict=True):
            eaters = {gid for line in group for gid in line.for_guests}
            orders.append(
                PlannedOrder(
                    restaurant_id=rid,
                    restaurant_name=catalog.restaurant.name,
                    items=[
                        PlannedItem(
                            menu_item_id=line.item.id,
                            name=line.item.name,
                            qty=line.qty,
                            is_veg=line.item.is_veg,
                            price_paise=line.item.price_paise or 0,
                            for_guests=line.for_guests,
                        )
                        for line in group
                    ],
                    coupon_code=price.coupon_code,
                    item_total_paise=price.item_total_paise,
                    delivery_paise=price.delivery_paise,
                    packaging_paise=price.packaging_paise,
                    taxes_paise=price.taxes_paise,
                    discount_paise=price.discount_paise,
                    to_pay_paise=price.to_pay_paise,
                    eta_minutes=catalog.restaurant.delivery_time_minutes,
                    note_to_restaurant=note_for_restaurant(eaters, guests),
                )
            )

    headcount = sum(g.headcount for g in guests) or 1
    total = sum(o.to_pay_paise for o in orders)
    per_person = math.ceil(total / headcount)
    plan_warnings = list(warnings)
    if budget_per_person_paise is not None and per_person > budget_per_person_paise:
        plan_warnings.append(
            f"₹{per_person / 100:.0f} per person is over the ₹{budget_per_person_paise / 100:.0f}"
            " budget"
        )

    guest_dishes: dict[str, list[str]] = {g.id: [] for g in guests}
    for lines in by_restaurant.values():
        for line in lines:
            for gid in line.for_guests:
                if gid in guest_dishes and line.item.name not in guest_dishes[gid]:
                    guest_dishes[gid].append(line.item.name)

    return Plan(
        label=draft.label,
        orders=orders,
        warnings=plan_warnings,
        compromises=[*compromises, *draft.compromises],
        guest_dishes=guest_dishes,
        total_paise=total,
        savings_paise=sum(o.discount_paise for o in orders),
        delivery_fees_paise=sum(o.delivery_paise for o in orders),
        cost_per_person_paise=per_person,
    )
