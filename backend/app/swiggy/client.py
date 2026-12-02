"""The SwiggyClient contract: the only way the rest of the app talks to Swiggy.

Every method mirrors one Swiggy Food MCP tool: same name, same arguments (snake_case here,
camelCase on the wire). MockSwiggyClient and RealSwiggyClient both implement it; agent nodes
depend on this Protocol only, so switching SWIGGY_MODE swaps the implementation without
touching agent code.

MVP scope (decided 2026-12-02): 12 tools, Cash on Delivery only. Not included yet:
UPI (get_payment_options, check_payment_status, confirm_order), create/delete_address,
get_food_order_details, get_food_delivery_status, report_error. Variants and add-ons are
not supported in cart updates yet.

Safety rules (CLAUDE.md §3) the callers must follow:
- place_food_order is NOT idempotent: on error or timeout, call get_food_orders to check
  whether the order went through before ever retrying.
- A cart holds one restaurant; changing restaurant clears it. Call flush_food_cart before
  starting each new order.
- place_food_order is only called from deterministic ordering code after host approval,
  never bound as an LLM tool.
"""

from typing import Protocol

from app.swiggy.models import (
    AddressBook,
    Cart,
    CartItemInput,
    Coupon,
    MenuSearch,
    OrderSummary,
    OrderTracking,
    PlacedOrder,
    RestaurantMenu,
    RestaurantSearch,
)


class SwiggyToolError(Exception):
    """A Swiggy tool call failed (isError / success: false).

    Swiggy has no stable error codes yet (docs: classify by message text), so we keep the
    tool name and Swiggy's message. `retryable` marks failures where trying again later may
    work (timeouts, upstream shedding); it never makes place_food_order safe to blind-retry.
    """

    def __init__(self, tool: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(f"{tool}: {message}")
        self.tool = tool
        self.message = message
        self.retryable = retryable


class SwiggyClient(Protocol):
    # ── Discover ──────────────────────────────────────────────────────────────────────
    async def get_addresses(self) -> AddressBook:
        """The host's saved delivery addresses (orders need an address id)."""
        ...

    async def search_restaurants(
        self, query: str, address_id: str, offset: int = 0
    ) -> RestaurantSearch:
        """Restaurants matching a cuisine or name, near the address."""
        ...

    async def get_restaurant_menu(
        self, restaurant_id: str, address_id: str, page: int = 1, page_size: int = 8
    ) -> RestaurantMenu:
        """One page of a restaurant's menu categories (max 8 per page, 10 dishes each)."""
        ...

    async def search_menu(
        self,
        query: str,
        address_id: str,
        restaurant_id: str | None = None,
        veg_only: bool = False,
        offset: int = 0,
    ) -> MenuSearch:
        """Dishes matching a name, in one restaurant or across restaurants."""
        ...

    # ── Cart ──────────────────────────────────────────────────────────────────────────
    async def update_food_cart(
        self,
        restaurant_id: str,
        cart_items: list[CartItemInput],
        address_id: str,
        restaurant_name: str | None = None,
    ) -> Cart:
        """Set the cart's items. A different restaurant replaces the whole cart."""
        ...

    async def get_food_cart(self, address_id: str, restaurant_name: str | None = None) -> Cart:
        """The live cart with final pricing (to_pay is what counts for the ₹1000 cap)."""
        ...

    async def flush_food_cart(self) -> None:
        """Empty the cart."""
        ...

    # ── Coupons ───────────────────────────────────────────────────────────────────────
    async def fetch_food_coupons(self, restaurant_id: str, address_id: str) -> list[Coupon]:
        """Coupons for the current cart. Swiggy returns only COD-valid coupons."""
        ...

    async def apply_food_coupon(self, coupon_code: str, address_id: str) -> Cart:
        """Try a coupon. Check cart.coupon_is_applied: a 0 discount means it did not apply."""
        ...

    # ── Order ─────────────────────────────────────────────────────────────────────────
    async def place_food_order(
        self,
        address_id: str,
        payment_method: str = "Cash",
        note_to_restaurant: str | None = None,
    ) -> PlacedOrder:
        """Place the current cart as a real order. NOT idempotent; see module docstring."""
        ...

    # ── Track ─────────────────────────────────────────────────────────────────────────
    async def get_food_orders(
        self, address_id: str, active_only: bool = False, order_count: int = 5
    ) -> list[OrderSummary]:
        """Recent orders, newest first. Used to check whether a failed placement went through."""
        ...

    async def track_food_order(self, order_id: str | None = None) -> list[OrderTracking]:
        """Live status and ETA for one order, or all active orders."""
        ...
