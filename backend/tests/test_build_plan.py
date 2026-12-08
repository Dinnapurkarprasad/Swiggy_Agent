"""Turning a draft into priced orders: quantities, ₹1000 splitting, coupons from the cart."""

import pytest

from app.models.enums import FoodType, SpiceLevel
from app.planner.build import (
    PlanBuildError,
    _Line,
    build_plan,
    note_for_restaurant,
    split_into_orders,
)
from app.planner.validate import ORDER_CAP_PAISE, check_draft
from app.swiggy.mock import MockSwiggyClient
from tests.factories import (
    HOME,
    balanced_plan,
    guest,
    mock_catalogs,
    party_guests,
    variety_plan,
)


async def build(draft, swiggy: MockSwiggyClient):  # type: ignore[no-untyped-def]
    catalogs = await mock_catalogs(swiggy)
    guests = party_guests()
    report = check_draft(draft, catalogs, guests)
    assert report.ok, report.errors
    return await build_plan(
        draft,
        catalogs,
        guests,
        swiggy,
        HOME,
        warnings=report.warnings,
        compromises=report.compromises,
    )


async def test_split_keeps_each_order_under_the_budget() -> None:
    catalogs = await mock_catalogs(MockSwiggyClient(), "r_biryani")
    biryani = catalogs["r_biryani"].items["bp_chicken_biryani"]
    raita = catalogs["r_biryani"].items["bp_raita"]
    orders = split_into_orders([_Line(biryani, 4, ["g1"]), _Line(raita, 2, ["g1"])], 850_00)
    totals = [sum((line.item.price_paise or 0) * line.qty for line in o) for o in orders]
    assert totals == [720_00, 600_00]  # first fit: 2 biryani + 2 raita, then 2 biryani
    assert all(t <= 850_00 for t in totals)
    assert sum(line.qty for o in orders for line in o) == 6


async def test_a_dish_over_the_budget_cannot_be_split() -> None:
    catalogs = await mock_catalogs(MockSwiggyClient(), "r_biryani")
    mutton = catalogs["r_biryani"].items["bp_mutton_biryani"]
    with pytest.raises(PlanBuildError):
        split_into_orders([_Line(mutton, 1, ["g1"])], 400_00)


async def test_big_order_is_split_and_every_order_fits_the_cap() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    plan = await build(balanced_plan(), swiggy)
    biryani_orders = [o for o in plan.orders if o.restaurant_id == "r_biryani"]
    # g1 (1.0) + g4 and plus-one, very hungry (2.4) = 3.4 portions → 4 biryanis, ₹1200.
    assert [i.qty for o in biryani_orders for i in o.items] == [2, 2]
    assert all(o.to_pay_paise <= ORDER_CAP_PAISE for o in plan.orders)
    assert plan.order_count == 3
    assert plan.total_paise == sum(o.to_pay_paise for o in plan.orders)
    assert (await swiggy.get_food_cart(HOME)).items == []  # pricing leaves the cart empty
    assert swiggy.placed_orders == []  # and never orders


async def test_coupon_savings_come_from_the_cart() -> None:
    plan = await build(variety_plan(), MockSwiggyClient(seed=1, coupon_failure_rate=0))
    momo = next(o for o in plan.orders if o.restaurant_id == "r_momo")
    assert momo.coupon_code == "PARTY100"
    assert momo.discount_paise == 100_00
    assert plan.savings_paise == sum(o.discount_paise for o in plan.orders)


async def test_failed_coupon_shows_no_savings() -> None:
    plan = await build(variety_plan(), MockSwiggyClient(seed=1, coupon_failure_rate=1.0))
    assert all(o.coupon_code is None and o.discount_paise == 0 for o in plan.orders)
    assert plan.savings_paise == 0


async def test_closed_restaurant_fails_the_plan() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    catalogs = await mock_catalogs(swiggy)
    swiggy.set_restaurant_open("r_momo", False)
    with pytest.raises(PlanBuildError, match="Momo Station"):
        await build_plan(
            variety_plan(), catalogs, party_guests(), swiggy, HOME, warnings=[], compromises=[]
        )


async def test_per_guest_view_and_budget_warning() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    catalogs = await mock_catalogs(swiggy)
    plan = await build_plan(
        variety_plan(),
        catalogs,
        party_guests(),
        swiggy,
        HOME,
        warnings=[],
        compromises=[],
        budget_per_person_paise=100_00,
    )
    assert plan.guest_dishes["g2"] == ["Jain pav bhaji"]
    assert any("budget" in w for w in plan.warnings)


def test_cooking_notes_for_jain_and_mild_guests() -> None:
    guests = [guest("g1", FoodType.JAIN, spice=SpiceLevel.MILD), guest("g2", spice=SpiceLevel.MILD)]
    note = note_for_restaurant({"g1", "g2"}, guests)
    assert (
        note == "Jain guests: no onion, no garlic, no root vegetables please. Please keep it mild"
    )
    assert note_for_restaurant({"g2"}, [guest("g2")]) is None
