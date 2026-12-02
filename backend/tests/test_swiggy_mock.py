"""MockSwiggyClient follows real Swiggy's rules (so bugs show up now, not on staging)."""

import pytest

from app.models.enums import SwiggyMode
from app.swiggy.client import SwiggyToolError
from app.swiggy.factory import get_swiggy_client
from app.swiggy.mock import MockSwiggyClient
from app.swiggy.models import CartItemInput

HOME = "addr_home"


def items(*pairs: tuple[str, int]) -> list[CartItemInput]:
    return [CartItemInput(menu_item_id=i, quantity=q) for i, q in pairs]


@pytest.fixture
def swiggy() -> MockSwiggyClient:
    # coupon_failure_rate=0: coupons behave predictably unless a test says otherwise.
    return MockSwiggyClient(seed=1, coupon_failure_rate=0)


# ── Switch ─────────────────────────────────────────────────────────────────────────────


def test_factory_returns_mock_in_mock_mode() -> None:
    assert isinstance(get_swiggy_client(SwiggyMode.MOCK), MockSwiggyClient)


def test_factory_refuses_real_modes_until_built() -> None:
    with pytest.raises(NotImplementedError):
        get_swiggy_client(SwiggyMode.STAGING)


# ── Discover ───────────────────────────────────────────────────────────────────────────


async def test_addresses_have_a_default(swiggy: MockSwiggyClient) -> None:
    book = await swiggy.get_addresses()
    assert book.resolution.default_address_id == HOME


async def test_search_includes_closed_restaurants_marked_closed(swiggy: MockSwiggyClient) -> None:
    result = await swiggy.search_restaurants("pizza", HOME)
    assert [(r.name, r.is_open) for r in result.restaurants] == [("Pizza Hub", False)]


async def test_search_matches_cuisine_and_dish(swiggy: MockSwiggyClient) -> None:
    by_cuisine = await swiggy.search_restaurants("south indian", HOME)
    by_dish = await swiggy.search_restaurants("pav bhaji", HOME)
    assert [r.id for r in by_cuisine.restaurants] == ["r_dosa"]
    assert [r.id for r in by_dish.restaurants] == ["r_chaat"]


async def test_empty_query_and_unknown_address_are_errors(swiggy: MockSwiggyClient) -> None:
    with pytest.raises(SwiggyToolError):
        await swiggy.search_restaurants("  ", HOME)
    with pytest.raises(SwiggyToolError):
        await swiggy.search_restaurants("biryani", "addr_nope")


async def test_menu_has_out_of_stock_and_unknown_veg_items(swiggy: MockSwiggyClient) -> None:
    menu = await swiggy.get_restaurant_menu("r_momo", HOME)
    by_id = {i.id: i for i in menu.items}
    assert by_id["ms_schezwan_noodles"].is_veg is None  # unknown, not veg
    biryani_menu = await swiggy.get_restaurant_menu("r_biryani", HOME)
    assert {i.id: i.in_stock for i in biryani_menu.items}["bp_paneer_biryani"] is False


async def test_search_menu_veg_only_skips_unknown(swiggy: MockSwiggyClient) -> None:
    result = await swiggy.search_menu("noodles", HOME, veg_only=True)
    assert result.items == []


# ── Cart rules ─────────────────────────────────────────────────────────────────────────


async def test_cart_prices_include_fees_and_tax(swiggy: MockSwiggyClient) -> None:
    cart = await swiggy.update_food_cart("r_dosa", items(("dc_plain_dosa", 2)), HOME)
    p = cart.pricing
    assert p.item_total_paise == 18000  # 2 x ₹90
    assert p.to_pay_paise == 18000 + 3000 + 2000 + 900  # + delivery ₹30, packaging ₹20, 5% tax


async def test_switching_restaurant_clears_cart(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_plain_dosa", 2)), HOME)
    cart = await swiggy.update_food_cart("r_momo", items(("ms_veg_momo", 1)), HOME)
    assert [i.menu_item_id for i in cart.items] == ["ms_veg_momo"]
    assert cart.restaurant is not None and cart.restaurant.id == "r_momo"


async def test_out_of_stock_and_closed_are_refused(swiggy: MockSwiggyClient) -> None:
    with pytest.raises(SwiggyToolError, match="out of stock"):
        await swiggy.update_food_cart("r_biryani", items(("bp_paneer_biryani", 1)), HOME)
    with pytest.raises(SwiggyToolError, match="not accepting orders"):
        await swiggy.update_food_cart("r_pizza", items(("ph_margherita", 1)), HOME)
    with pytest.raises(SwiggyToolError, match="not found"):
        await swiggy.update_food_cart("r_dosa", items(("fake_item", 1)), HOME)


async def test_flush_empties_cart(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_idli", 1)), HOME)
    await swiggy.flush_food_cart()
    assert (await swiggy.get_food_cart(HOME)).items == []


# ── Coupons ────────────────────────────────────────────────────────────────────────────


async def test_coupon_applies_above_minimum(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_biryani", items(("bp_chicken_biryani", 2)), HOME)  # ₹600
    cart = await swiggy.apply_food_coupon("PARTY100", HOME)
    assert cart.coupon_is_applied
    assert cart.offers.coupon_discount_paise == 10000


async def test_coupon_below_minimum_shows_zero_discount(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_idli", 1)), HOME)  # ₹80
    cart = await swiggy.apply_food_coupon("PARTY100", HOME)
    assert cart.offers.coupon_applied == "PARTY100"  # the trap: code shown...
    assert not cart.coupon_is_applied  # ...but nothing taken off


async def test_coupon_can_fail_at_random() -> None:
    flaky = MockSwiggyClient(seed=1, coupon_failure_rate=1.0)
    await flaky.update_food_cart("r_biryani", items(("bp_chicken_biryani", 2)), HOME)
    cart = await flaky.apply_food_coupon("PARTY100", HOME)
    assert not cart.coupon_is_applied


async def test_fetch_coupons_marks_applicability(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_masala_dosa", 3)), HOME)  # ₹360
    coupons = {c.code: c.applicable for c in await swiggy.fetch_food_coupons("r_dosa", HOME)}
    assert coupons == {"PARTY100": False, "SAVE50": True}


# ── Ordering ───────────────────────────────────────────────────────────────────────────


async def test_place_cod_order_then_cart_is_empty(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_plain_dosa", 2)), HOME)
    order = await swiggy.place_food_order(HOME, note_to_restaurant="Jain: no onion, no garlic")
    assert order.status == "CONFIRMED"
    assert order.total_paise == 23900
    assert (await swiggy.get_food_cart(HOME)).items == []
    assert swiggy.placed_orders[0]["mockNoteToRestaurant"] == "Jain: no onion, no garlic"


async def test_order_over_1000_including_fees_is_refused(swiggy: MockSwiggyClient) -> None:
    # Items ₹900, but delivery + packaging + tax push it to ₹1,050.
    await swiggy.update_food_cart("r_biryani", items(("bp_chicken_biryani", 3)), HOME)
    with pytest.raises(SwiggyToolError, match="exceeds the ₹1000 limit"):
        await swiggy.place_food_order(HOME)
    assert swiggy.placed_orders == []


async def test_non_cash_and_empty_cart_are_refused(swiggy: MockSwiggyClient) -> None:
    with pytest.raises(SwiggyToolError, match="empty"):
        await swiggy.place_food_order(HOME)
    await swiggy.update_food_cart("r_dosa", items(("dc_idli", 1)), HOME)
    with pytest.raises(SwiggyToolError, match="Cash on Delivery"):
        await swiggy.place_food_order(HOME, payment_method="UPI")


async def test_restaurant_closing_before_order_is_refused(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_idli", 1)), HOME)
    swiggy.set_restaurant_open("r_dosa", False)
    with pytest.raises(SwiggyToolError, match="closed"):
        await swiggy.place_food_order(HOME)


async def test_timeout_after_placing_still_creates_the_order(swiggy: MockSwiggyClient) -> None:
    """Why place_food_order must never be blindly retried."""
    await swiggy.update_food_cart("r_dosa", items(("dc_idli", 1)), HOME)
    swiggy.fail_next_order_after_placing()
    with pytest.raises(SwiggyToolError) as err:
        await swiggy.place_food_order(HOME)
    assert err.value.retryable
    recent = await swiggy.get_food_orders(HOME)
    assert len(recent) == 1  # it went through: retrying would order twice


async def test_tracking_moves_to_delivered(swiggy: MockSwiggyClient) -> None:
    await swiggy.update_food_cart("r_dosa", items(("dc_idli", 1)), HOME)
    order = await swiggy.place_food_order(HOME)
    assert order.order_id is not None
    statuses = [(await swiggy.track_food_order(order.order_id))[0].order_status for _ in range(5)]
    assert statuses == ["CONFIRMED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "DELIVERED"]
    assert await swiggy.get_food_orders(HOME, active_only=True) == []


async def test_instances_do_not_share_state() -> None:
    a, b = MockSwiggyClient(), MockSwiggyClient()
    a.set_restaurant_open("r_dosa", False)
    result = await b.search_restaurants("dosa", HOME)
    assert result.restaurants[0].is_open
