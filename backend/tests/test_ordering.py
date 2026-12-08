"""Placing orders safely (CLAUDE.md §3.4, §3.5, §3.7) and tracking them."""

from app.ordering.place import place_one_order
from app.ordering.schema import OrderOutcome
from app.ordering.track import poll_orders
from app.planner.build import build_plan
from app.planner.schema import Plan
from app.swiggy.client import SwiggyToolError
from app.swiggy.mock import MockSwiggyClient
from app.swiggy.models import OrderSummary
from tests.factories import HOME, mock_catalogs, party_guests, variety_plan


async def approved_plan(swiggy: MockSwiggyClient) -> Plan:
    catalogs = await mock_catalogs(swiggy)
    return await build_plan(
        variety_plan(), catalogs, party_guests(), swiggy, HOME, warnings=[], compromises=[]
    )


async def test_order_is_placed() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    plan = await approved_plan(swiggy)
    result = await place_one_order(swiggy, plan.orders[0], 0, HOME)
    assert result.outcome is OrderOutcome.PLACED
    assert result.swiggy_order_id == swiggy.placed_orders[0]["orderId"]
    assert result.to_pay_paise == plan.orders[0].to_pay_paise
    assert result.for_guests == ["g2"]


async def test_timeout_after_placing_is_not_ordered_twice() -> None:
    """The order went through but Swiggy said 'timeout'. We must find it, not retry."""
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    plan = await approved_plan(swiggy)
    swiggy.fail_next_order_after_placing()
    result = await place_one_order(swiggy, plan.orders[0], 0, HOME)
    assert result.outcome is OrderOutcome.PLACED
    assert result.recovered_after_error
    assert len(swiggy.placed_orders) == 1  # exactly one order, no duplicate
    assert result.swiggy_order_id == swiggy.placed_orders[0]["orderId"]


async def test_closed_restaurant_fails_without_placing() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    plan = await approved_plan(swiggy)
    swiggy.set_restaurant_open(plan.orders[0].restaurant_id, False)
    result = await place_one_order(swiggy, plan.orders[0], 0, HOME)
    assert result.outcome is OrderOutcome.FAILED
    assert "not accepting orders" in (result.error or "")
    assert swiggy.placed_orders == []


async def test_price_higher_than_approved_stops() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    plan = await approved_plan(swiggy)
    order = next(o for o in plan.orders if o.coupon_code)  # priced with a coupon
    swiggy_without_coupons = MockSwiggyClient(seed=1, coupon_failure_rate=1.0)
    result = await place_one_order(swiggy_without_coupons, order, 0, HOME)
    assert result.outcome is OrderOutcome.FAILED
    assert "went up" in (result.error or "")
    assert swiggy_without_coupons.placed_orders == []


class BlindMock(MockSwiggyClient):
    """get_food_orders works once (the snapshot before placing), then fails."""

    def __init__(self) -> None:
        super().__init__(seed=1, coupon_failure_rate=0)
        self.order_reads = 0

    async def get_food_orders(
        self, address_id: str, active_only: bool = False, order_count: int = 5
    ) -> list[OrderSummary]:
        self.order_reads += 1
        if self.order_reads > 1:
            raise SwiggyToolError("get_food_orders", "Upstream error", retryable=True)
        return await super().get_food_orders(address_id, active_only, order_count)


async def test_unknown_outcome_is_reported_not_retried() -> None:
    swiggy = BlindMock()
    plan = await approved_plan(swiggy)
    swiggy.fail_next_order_after_placing()
    result = await place_one_order(swiggy, plan.orders[0], 0, HOME)
    assert result.outcome is OrderOutcome.UNCERTAIN
    assert "Check the Swiggy app" in (result.error or "")
    assert len(swiggy.placed_orders) == 1  # the one that went through; no retry


async def test_tracking_runs_until_delivered() -> None:
    swiggy = MockSwiggyClient(seed=1, coupon_failure_rate=0)
    plan = await approved_plan(swiggy)
    order_id = (await place_one_order(swiggy, plan.orders[0], 0, HOME)).swiggy_order_id
    assert order_id
    seen, tracking = [], {}
    for _ in range(6):
        tracking = await poll_orders(swiggy, [order_id], tracking)
        seen.append(tracking[order_id].status)
    assert seen[:4] == ["CONFIRMED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    assert tracking[order_id].finished
