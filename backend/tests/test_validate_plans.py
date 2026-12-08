"""validate_plans: every hard rule, tested with deliberately bad plans (CLAUDE.md §9.1)."""

import pytest

from app.planner.catalog import RestaurantCatalog
from app.planner.schema import Plan, PlannedItem, PlannedOrder
from app.planner.validate import check_draft, check_priced_plan
from app.swiggy.mock import MockSwiggyClient
from tests.factories import balanced_plan, draft, mock_catalogs, party_guests, variety_plan

Catalogs = dict[str, RestaurantCatalog]


@pytest.fixture
async def catalogs() -> Catalogs:
    return await mock_catalogs(MockSwiggyClient(seed=1, coupon_failure_rate=0))


def errors_of(d, catalogs: Catalogs) -> list[str]:  # type: ignore[no-untyped-def]
    return check_draft(d, catalogs, party_guests()).errors


# ── Good plans pass ────────────────────────────────────────────────────────────────────


async def test_good_plans_have_no_errors(catalogs: Catalogs) -> None:
    assert errors_of(variety_plan(), catalogs) == []
    assert errors_of(balanced_plan(), catalogs) == []


# ── Bad plans fail ─────────────────────────────────────────────────────────────────────


async def test_allergen_in_a_dish(catalogs: Catalogs) -> None:
    # g1 is allergic to nuts; the salan "Contains peanuts".
    bad = draft(
        "Bad",
        ("r_biryani", [("bp_chicken_biryani", ["g1", "g4"]), ("bp_salan", ["g1"])]),
        ("r_dosa", [("dc_plain_dosa", ["g2", "g3"])]),
    )
    assert errors_of(bad, catalogs) == ["Bad: g1 can't have it: Mirchi ka salan mentions nuts"]


async def test_guest_left_without_a_main(catalogs: Catalogs) -> None:
    # g3 only gets a side.
    bad = draft(
        "Bad",
        ("r_biryani", [("bp_chicken_biryani", ["g1", "g4"])]),
        ("r_chaat", [("mc_jain_pav_bhaji", ["g2"]), ("mc_pani_puri", ["g3"])]),
    )
    assert errors_of(bad, catalogs) == ["Bad: g3 has no main dish they can eat"]


async def test_fake_menu_item_id(catalogs: Catalogs) -> None:
    bad = variety_plan()
    bad.restaurants[0].items[0].menu_item_id = "mc_invented_dish"
    errors = errors_of(bad, catalogs)
    assert (
        "Max variety: menu_item_id mc_invented_dish doesn't exist at Mumbai Chaat House" in errors
    )


async def test_out_of_stock_item(catalogs: Catalogs) -> None:
    bad = draft(
        "Bad",
        ("r_biryani", [("bp_chicken_biryani", ["g1", "g4"]), ("bp_paneer_biryani", ["g2"])]),
        ("r_dosa", [("dc_plain_dosa", ["g2", "g3"])]),
    )
    assert errors_of(bad, catalogs) == ["Bad: Paneer biryani at Biryani Point is out of stock"]


async def test_unknown_restaurant_and_guest(catalogs: Catalogs) -> None:
    bad = variety_plan()
    bad.restaurants[0].restaurant_id = "r_nowhere"
    bad.restaurants[1].items[1].for_guests = ["g3", "g99"]
    errors = errors_of(bad, catalogs)
    assert "Max variety: restaurant r_nowhere isn't a choice" in errors
    assert "Max variety: unknown guest id g99" in errors
    assert "Max variety: g2 has no main dish they can eat" in errors


async def test_wrong_diet(catalogs: Catalogs) -> None:
    # Veg guest g3 gets noodles with no veg flag; Jain guest g2 gets masala dosa.
    bad = draft(
        "Bad",
        ("r_momo", [("ms_chicken_momo", ["g1", "g4"]), ("ms_schezwan_noodles", ["g3"])]),
        ("r_dosa", [("dc_masala_dosa", ["g2"])]),
    )
    errors = errors_of(bad, catalogs)
    assert "Bad: g3 can't have it: Schezwan noodles: Swiggy doesn't say if it's veg" in errors
    assert "Bad: g2 can't have it: Masala dosa has onion, garlic or root vegetables" in errors


# ── Warnings and compromises ───────────────────────────────────────────────────────────


async def test_warnings_for_things_swiggy_cant_confirm(catalogs: Catalogs) -> None:
    report = check_draft(balanced_plan(), catalogs, party_guests())
    assert "Jain prep not confirmed for Plain dosa (Dosa Corner)" in report.warnings
    assert "Halal not confirmed for Chicken dum biryani (Biryani Point)" in report.warnings
    assert any("don't list allergens: confirm nuts for g1" in w for w in report.warnings)


async def test_compromises_found_in_code(catalogs: Catalogs) -> None:
    report = check_draft(balanced_plan(), catalogs, party_guests())
    assert "g2's favourite (Pav bhaji) isn't in this plan" in report.compromises
    assert "g4's favourite (Momos) isn't in this plan" in report.compromises
    assert not any("g1's favourite" in c for c in report.compromises)  # biryani is there


# ── Priced checks ──────────────────────────────────────────────────────────────────────


def priced_plan(to_pay: int, discount: int = 0, coupon: str | None = None) -> Plan:
    order = PlannedOrder(
        restaurant_id="r_dosa",
        restaurant_name="Dosa Corner",
        items=[
            PlannedItem(
                menu_item_id="dc_plain_dosa",
                name="Plain dosa",
                qty=1,
                is_veg=True,
                price_paise=9000,
                for_guests=["g3"],
            )
        ],
        coupon_code=coupon,
        item_total_paise=to_pay,
        delivery_paise=0,
        packaging_paise=0,
        taxes_paise=0,
        discount_paise=discount,
        to_pay_paise=to_pay,
    )
    return Plan(
        label="P",
        orders=[order],
        total_paise=to_pay,
        savings_paise=discount,
        delivery_fees_paise=0,
        cost_per_person_paise=to_pay,
    )


def test_order_of_1000_rupees_is_allowed() -> None:
    assert check_priced_plan(priced_plan(1000_00)) == []


def test_order_of_1001_rupees_is_rejected() -> None:
    assert check_priced_plan(priced_plan(1001_00)) == [
        "P: the order at Dosa Corner is ₹1001.00, over the ₹1000 limit"
    ]


def test_coupon_without_confirmed_discount_is_rejected() -> None:
    errors = check_priced_plan(priced_plan(500_00, discount=0, coupon="PARTY100"))
    assert errors == ["P: coupon PARTY100 shown at Dosa Corner but the cart gave no discount"]


def test_savings_must_match_cart_discounts() -> None:
    plan = priced_plan(500_00, discount=100_00, coupon="PARTY100")
    plan.savings_paise = 150_00
    assert check_priced_plan(plan) == ["P: savings don't match the discounts the carts confirmed"]
