"""Place the approved plan's orders on Swiggy, one cart at a time. Deterministic code only.

This is the ONLY module that calls place_food_order (CLAUDE.md §3.1). It runs inside the
place_orders node, after the host approved a plan, and the LLM never sees it.

For each order, in plan order:
1. flush_food_cart, then update_food_cart (one restaurant per cart).
2. Re-apply the coupon the plan was priced with and read the live cart. If the total is
   higher than what the host approved, or over ₹1000, stop: the host approved a price.
3. place_food_order (Cash on Delivery for the MVP).
4. On ANY error: call get_food_orders and look for a new order at this restaurant before
   doing anything else. place_food_order is not idempotent, so a blind retry could order
   the food twice. Only a retryable error with no new order gets one more try.

The place_orders node calls place_one_order once per graph step, so every placed order is
saved in the checkpoint before the next one starts. If an order fails, the node skips the
rest and the host is told (partial failure, §3.7). Nothing is re-planned or re-ordered
silently.
"""

from app.log import get_logger
from app.ordering.schema import OrderOutcome, OrderResult
from app.planner.schema import PlannedOrder
from app.planner.validate import ORDER_CAP_PAISE
from app.swiggy.client import SwiggyClient, SwiggyToolError
from app.swiggy.models import CartItemInput

log = get_logger(__name__)

PAYMENT_METHOD = "Cash"  # COD only in the MVP; UPI comes with staging (Milestone 5)
RECENT_ORDERS_TO_CHECK = 10


class _Stop(Exception):
    def __init__(self, outcome: OrderOutcome, message: str) -> None:
        super().__init__(message)
        self.outcome = outcome
        self.message = message


async def _recent_order_ids(swiggy: SwiggyClient, address_id: str) -> set[str] | None:
    try:
        orders = await swiggy.get_food_orders(address_id, order_count=RECENT_ORDERS_TO_CHECK)
    except SwiggyToolError:
        return None
    return {o.order_id for o in orders}


async def _new_order_here(
    swiggy: SwiggyClient, address_id: str, restaurant_id: str, before: set[str]
) -> str | None:
    """The id of an order at this restaurant that wasn't there before we tried. Raises _Stop
    if Swiggy can't tell us, because then we can't know whether it was placed."""
    try:
        orders = await swiggy.get_food_orders(address_id, order_count=RECENT_ORDERS_TO_CHECK)
    except SwiggyToolError as exc:
        raise _Stop(
            OrderOutcome.UNCERTAIN,
            f"Placing failed and we couldn't check whether it went through ({exc.message}). "
            "Check the Swiggy app before trying again.",
        ) from exc
    new = [o for o in orders if o.order_id not in before and o.restaurant_id == restaurant_id]
    return new[0].order_id if new else None


async def _prepare_cart(swiggy: SwiggyClient, order: PlannedOrder, address_id: str) -> int:
    """Build the cart again and check its live price. Returns to_pay in paise."""
    await swiggy.flush_food_cart()
    cart = await swiggy.update_food_cart(
        order.restaurant_id,
        [CartItemInput(menu_item_id=i.menu_item_id, quantity=i.qty) for i in order.items],
        address_id,
        restaurant_name=order.restaurant_name,
    )
    if order.coupon_code:
        for _ in range(2):  # a coupon can fail once at random; try it one more time
            cart = await swiggy.apply_food_coupon(order.coupon_code, address_id)
            if cart.coupon_is_applied:
                break
    cart = await swiggy.get_food_cart(address_id, order.restaurant_name)
    to_pay = cart.pricing.to_pay_paise
    if to_pay > ORDER_CAP_PAISE:
        raise _Stop(OrderOutcome.FAILED, f"The cart is now ₹{to_pay / 100:.2f}, over ₹1000")
    if to_pay > order.to_pay_paise:
        raise _Stop(
            OrderOutcome.FAILED,
            f"The price went up from ₹{order.to_pay_paise / 100:.2f} to ₹{to_pay / 100:.2f} "
            "since you approved it",
        )
    return to_pay


async def place_one_order(
    swiggy: SwiggyClient, order: PlannedOrder, index: int, address_id: str
) -> OrderResult:
    result = OrderResult(
        index=index,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant_name,
        outcome=OrderOutcome.FAILED,
        for_guests=sorted({g for item in order.items for g in item.for_guests}),
    )
    try:
        result.to_pay_paise = await _prepare_cart(swiggy, order, address_id)
        before = await _recent_order_ids(swiggy, address_id)
        if before is None:
            raise _Stop(OrderOutcome.FAILED, "Couldn't read recent orders before placing")

        for attempt in (1, 2):
            try:
                placed = await swiggy.place_food_order(
                    address_id, PAYMENT_METHOD, note_to_restaurant=order.note_to_restaurant
                )
            except SwiggyToolError as exc:
                # Never retry before checking whether the order went through anyway.
                found = await _new_order_here(swiggy, address_id, order.restaurant_id, before)
                if found:
                    result.outcome = OrderOutcome.PLACED
                    result.swiggy_order_id = found
                    result.recovered_after_error = True
                    return result
                if exc.retryable and attempt == 1:
                    log.warning("place_food_order retrying", extra={"tool": "place_food_order"})
                    continue
                raise _Stop(OrderOutcome.FAILED, exc.message) from exc
            if placed.status == "PENDING_PAYMENT":
                # Not possible with COD; UPI handling (check_payment_status → confirm_order)
                # arrives with staging. Never report a pending order as placed.
                raise _Stop(OrderOutcome.UNCERTAIN, "Order is waiting for payment")
            result.outcome = OrderOutcome.PLACED
            result.swiggy_order_id = placed.order_id
            return result
        raise _Stop(OrderOutcome.FAILED, "Order wasn't placed")  # pragma: no cover
    except _Stop as stop:
        result.outcome = stop.outcome
        result.error = stop.message
    except SwiggyToolError as exc:  # cart building failed: nothing was placed
        result.outcome = OrderOutcome.FAILED
        result.error = exc.message
    return result


def skipped_result(order: PlannedOrder, index: int) -> OrderResult:
    """An order we didn't attempt because an earlier one wasn't placed."""
    return OrderResult(
        index=index,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant_name,
        outcome=OrderOutcome.SKIPPED,
        for_guests=sorted({g for item in order.items for g in item.for_guests}),
    )
