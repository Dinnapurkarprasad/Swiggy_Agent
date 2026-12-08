"""validate_plans: the hard checks on every plan, in code (CLAUDE.md §3, PRD §7).

Two stages, because some checks need the live Swiggy cart:

1. check_draft() runs on what the LLM returned, before anything is priced:
   - every restaurant and menu_item_id exists, and every dish is in stock and orderable;
   - every guest id is real, and no guest gets a dish that breaks their diet or allergies;
   - every guest has at least one main they can eat.
   It also collects warnings (Jain/halal not confirmed, allergens not listed) and the
   compromises code can see (a skipped favourite dish, a spicy dish for a mild guest).

2. check_priced_plan() runs after build.py priced each order in a real cart:
   - every order's to_pay (after coupon, fees included) is ≤ ₹1000;
   - a coupon and its savings appear only when the cart confirmed a discount.

Both return messages instead of raising, so the agent can send the errors back to the LLM
for a retry and the host can see the warnings.
"""

import re

from pydantic import BaseModel

from app.models.enums import SpiceLevel
from app.planner.catalog import RestaurantCatalog
from app.planner.diet import check_dish
from app.planner.dish import MAIN_COURSES
from app.planner.guests import GuestProfile
from app.planner.schema import Plan, PlanDraft

ORDER_CAP_PAISE = 1000_00  # Swiggy Builders Club v1: ₹1000 per order, after coupon, with fees


class DraftReport(BaseModel):
    errors: list[str] = []
    warnings: list[str] = []
    compromises: list[str] = []

    @property
    def ok(self) -> bool:
        return not self.errors


def _add(messages: list[str], message: str) -> None:
    if message not in messages:
        messages.append(message)


def check_draft(
    draft: PlanDraft, catalogs: dict[str, RestaurantCatalog], guests: list[GuestProfile]
) -> DraftReport:
    report = DraftReport()
    by_id = {g.id: g for g in guests}
    mains: dict[str, int] = {g.id: 0 for g in guests}
    dishes_for: dict[str, list[str]] = {g.id: [] for g in guests}
    label = draft.label

    for picked in draft.restaurants:
        catalog = catalogs.get(picked.restaurant_id)
        if catalog is None:
            _add(report.errors, f"{label}: restaurant {picked.restaurant_id} isn't a choice")
            continue
        r_name = catalog.restaurant.name
        for draft_item in picked.items:
            item = catalog.items.get(draft_item.menu_item_id)
            if item is None:
                _add(
                    report.errors,
                    f"{label}: menu_item_id {draft_item.menu_item_id} doesn't exist at {r_name}",
                )
                continue
            if not item.in_stock:
                _add(report.errors, f"{label}: {item.name} at {r_name} is out of stock")
                continue
            if not item.orderable:
                _add(report.errors, f"{label}: {item.name} at {r_name} can't be ordered")
                continue
            for gid in draft_item.for_guests:
                guest = by_id.get(gid)
                if guest is None:
                    _add(report.errors, f"{label}: unknown guest id {gid}")
                    continue
                verdict = check_dish(item.name, item.text, item.facts, guest)
                for block in verdict.blocks:
                    _add(report.errors, f"{label}: {gid} can't have it: {block}")
                if not verdict.ok:
                    continue
                for warning in verdict.warnings:
                    _add(report.warnings, f"{warning} ({r_name})")
                dishes_for[gid].append(item.name)
                if item.facts.course in MAIN_COURSES:
                    mains[gid] += 1
                if guest.spice is SpiceLevel.MILD and item.facts.spicy:
                    _add(report.compromises, f"{gid} asked for mild, but {item.name} is spicy")

    for g in guests:
        if mains[g.id] == 0:
            _add(report.errors, f"{label}: {g.id} has no main dish they can eat")
        if g.allergies:
            allergies = ", ".join(a.replace("_", "/") for a in g.allergies)
            _add(
                report.warnings,
                f"Swiggy menus don't list allergens: confirm {allergies} for {g.id}'s dishes "
                "with the restaurant",
            )
        if g.other_allergy:
            _add(
                report.warnings,
                f"{g.id} listed another allergy ({g.other_allergy}); it can't be checked "
                "automatically",
            )
        if g.fav_dish and dishes_for[g.id] and not _has_favourite(g.fav_dish, dishes_for[g.id]):
            _add(report.compromises, f"{g.id}'s favourite ({g.fav_dish}) isn't in this plan")

    return report


def _has_favourite(fav: str, dish_names: list[str]) -> bool:
    words = [w for w in re.findall(r"[a-zA-Z]+", fav.lower()) if len(w) >= 3]
    names = " ".join(dish_names).lower()
    return bool(words) and all(re.search(rf"\b{re.escape(w)}", names) for w in words)


def check_priced_plan(plan: Plan, cap_paise: int = ORDER_CAP_PAISE) -> list[str]:
    errors: list[str] = []
    for order in plan.orders:
        if order.to_pay_paise > cap_paise:
            errors.append(
                f"{plan.label}: the order at {order.restaurant_name} is "
                f"₹{order.to_pay_paise / 100:.2f}, over the ₹{cap_paise // 100} limit"
            )
        if order.coupon_code and order.discount_paise <= 0:
            errors.append(
                f"{plan.label}: coupon {order.coupon_code} shown at {order.restaurant_name} "
                "but the cart gave no discount"
            )
    if plan.savings_paise != sum(o.discount_paise for o in plan.orders):
        errors.append(f"{plan.label}: savings don't match the discounts the carts confirmed")
    return errors
