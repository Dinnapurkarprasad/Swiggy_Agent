"""MockSwiggyClient: a fake Swiggy that behaves like the real one, rules and failures included.

If the mock is too friendly we only find bugs on staging (CLAUDE.md §4), so it enforces:
- the ₹1000 cap: place_food_order rejects carts whose to_pay is over ₹1000 (fees included);
- one restaurant per cart: adding items from another restaurant silently clears the cart;
- closed restaurants and out-of-stock dishes are refused;
- coupons can fail: below the minimum order, or at random (coupon_failure_rate). A failed
  coupon still shows its code with a ₹0 discount, like real Swiggy;
- Cash on Delivery only (the MVP's payment method);
- place_food_order is not idempotent, and can be made to time out AFTER the order went
  through (fail_next_order_after_placing), so retry code must check get_food_orders.

All responses are built in Swiggy's raw format and parsed through the same models the real
client uses. State (cart, orders) lives in memory, per instance.

Assumption to re-check on staging: update_food_cart sets the quantity of each item it is
given and keeps the other items already in the cart (the docs don't say add vs replace).
"""

import copy
import random
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from itertools import count
from typing import Any

from app.swiggy.client import SwiggyToolError
from app.swiggy.mock_data import ADDRESSES, COUPONS, DEFAULT_ADDRESS_ID, RESTAURANTS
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

CAP_PAISE = 1000_00
PACKAGING_PAISE = 20_00
TAX_RATE = Decimal("0.05")

# What track_food_order reports on successive calls: status, title, subtitle, ETA.
TRACK_STEPS: list[tuple[str, str, str, str | None]] = [
    ("CONFIRMED", "Order confirmed", "The restaurant has your order", "35 mins"),
    ("PREPARING", "Food is being prepared", "Packing soon", "25 mins"),
    ("OUT_FOR_DELIVERY", "On the way", "Your delivery partner is nearby", "10 mins"),
    ("DELIVERED", "Delivered", "Enjoy your meal", None),
]


def _paise(rupees: float | int) -> int:
    return int((Decimal(str(rupees)) * 100).quantize(Decimal(1), ROUND_HALF_UP))


def _rupees(paise: int) -> float:
    """Swiggy sends rupees as numbers; the models convert them back to paise."""
    return float(Decimal(paise) / 100)


@dataclass
class _CartState:
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    quantities: dict[str, int] = field(default_factory=dict)  # menu_item_id -> quantity
    coupon_code: str | None = None
    coupon_failed: bool = False


class MockSwiggyClient:
    def __init__(self, *, seed: int | None = None, coupon_failure_rate: float = 0.2) -> None:
        # Own copy, so test controls (closing a restaurant) never leak between instances.
        self._restaurants: dict[str, dict[str, Any]] = {
            r["id"]: copy.deepcopy(r) for r in RESTAURANTS
        }
        self._rng = random.Random(seed)
        self._coupon_failure_rate = coupon_failure_rate
        self._cart = _CartState()
        self._orders: list[dict[str, Any]] = []  # newest first
        self._order_ids = count(1)
        self._timeout_next_order = False

    # ── Test controls (not part of SwiggyClient) ──────────────────────────────────────

    def set_restaurant_open(self, restaurant_id: str, is_open: bool) -> None:
        """Simulate a restaurant opening or closing between search and order."""
        self._restaurants[restaurant_id]["availabilityStatus"] = "OPEN" if is_open else "CLOSED"

    def fail_next_order_after_placing(self) -> None:
        """Next place_food_order creates the order, then raises a timeout anyway."""
        self._timeout_next_order = True

    @property
    def placed_orders(self) -> list[dict[str, Any]]:
        return self._orders

    # ── Discover ──────────────────────────────────────────────────────────────────────

    async def get_addresses(self) -> AddressBook:
        return AddressBook.model_validate(
            {
                "addresses": ADDRESSES,
                "resolution": {
                    "defaultAddressId": DEFAULT_ADDRESS_ID,
                    "resolutionSource": "ranked_saved_address",
                    "needsUserClarification": len(ADDRESSES) > 1,
                },
            }
        )

    async def search_restaurants(
        self, query: str, address_id: str, offset: int = 0
    ) -> RestaurantSearch:
        tool = "search_restaurants"
        self._require_address(tool, address_id)
        q = self._require_query(tool, query)
        matches = [r for r in self._restaurants.values() if self._restaurant_matches(r, q)]
        page = matches[offset : offset + 10]
        return RestaurantSearch.model_validate(
            {
                "restaurants": [self._restaurant_card(r) for r in page],
                "hasMore": offset + 10 < len(matches),
                "nextOffset": offset + 10 if offset + 10 < len(matches) else None,
            }
        )

    async def get_restaurant_menu(
        self, restaurant_id: str, address_id: str, page: int = 1, page_size: int = 8
    ) -> RestaurantMenu:
        tool = "get_restaurant_menu"
        self._require_address(tool, address_id)
        r = self._restaurant(tool, restaurant_id)
        size = max(1, min(page_size, 8))
        start = (page - 1) * size
        categories = r["categories"]
        return RestaurantMenu.model_validate(
            {
                "restaurant": {
                    "id": r["id"],
                    "name": r["name"],
                    "areaName": r["areaName"],
                    "cuisines": r["cuisines"],
                    "isOpen": r["availabilityStatus"] == "OPEN",
                    "deliveryTime": r["deliveryTimeMinutes"],
                },
                "categories": categories[start : start + size],
                "page": page,
                "hasMore": start + size < len(categories),
            }
        )

    async def search_menu(
        self,
        query: str,
        address_id: str,
        restaurant_id: str | None = None,
        veg_only: bool = False,
        offset: int = 0,
    ) -> MenuSearch:
        tool = "search_menu"
        self._require_address(tool, address_id)
        q = self._require_query(tool, query)
        scope = (
            [self._restaurant(tool, restaurant_id)]
            if restaurant_id
            else list(self._restaurants.values())
        )
        found = [
            {
                **item,
                "menu_item_id": item["id"],
                "restaurant_id": r["id"],
                "restaurant_name": r["name"],
            }
            for r in scope
            for category in r["categories"]
            for item in category["items"]
            if q in item["name"].lower() or q in category["title"].lower()
            if not veg_only or item.get("isVeg") is True
        ]
        page = found[offset : offset + 10]
        return MenuSearch.model_validate(
            {
                "items": page,
                "hasMore": offset + 10 < len(found),
                "nextOffset": offset + 10 if offset + 10 < len(found) else None,
            }
        )

    # ── Cart ──────────────────────────────────────────────────────────────────────────

    async def update_food_cart(
        self,
        restaurant_id: str,
        cart_items: list[CartItemInput],
        address_id: str,
        restaurant_name: str | None = None,
    ) -> Cart:
        tool = "update_food_cart"
        self._require_address(tool, address_id)
        r = self._restaurant(tool, restaurant_id)
        if r["availabilityStatus"] != "OPEN":
            raise SwiggyToolError(tool, f"{r['name']} is not accepting orders right now")
        # Check every item before changing anything.
        for wanted in cart_items:
            item = self._find_item(r, wanted.menu_item_id)
            if item is None:
                raise SwiggyToolError(tool, f"Item {wanted.menu_item_id} not found at {r['name']}")
            if not item.get("inStock"):
                raise SwiggyToolError(tool, f"{item['name']} is out of stock")
        if self._cart.restaurant_id != restaurant_id:
            # One restaurant per cart: switching restaurant clears the cart.
            self._cart = _CartState(restaurant_id=r["id"], restaurant_name=r["name"])
        for wanted in cart_items:
            self._cart.quantities[wanted.menu_item_id] = wanted.quantity
        return self._build_cart()

    async def get_food_cart(self, address_id: str, restaurant_name: str | None = None) -> Cart:
        self._require_address("get_food_cart", address_id)
        return self._build_cart(with_payment_methods=True)

    async def flush_food_cart(self) -> None:
        self._cart = _CartState()

    # ── Coupons ───────────────────────────────────────────────────────────────────────

    async def fetch_food_coupons(self, restaurant_id: str, address_id: str) -> list[Coupon]:
        tool = "fetch_food_coupons"
        self._require_address(tool, address_id)
        self._restaurant(tool, restaurant_id)
        cart_here = self._cart.restaurant_id == restaurant_id
        item_total = self._item_total_paise() if cart_here else 0
        return [
            Coupon.model_validate(
                {
                    "id": code,
                    "applicable": cart_here and item_total >= _paise(rule["mockMinOrder"]),
                    "title": rule["title"],
                    "description": rule["description"],
                }
            )
            for code, rule in COUPONS.items()
        ]

    async def apply_food_coupon(self, coupon_code: str, address_id: str) -> Cart:
        tool = "apply_food_coupon"
        self._require_address(tool, address_id)
        if not self._cart.quantities:
            raise SwiggyToolError(tool, "Cart is empty")
        if coupon_code not in COUPONS:
            raise SwiggyToolError(tool, f"Coupon {coupon_code} is not valid")
        self._cart.coupon_code = coupon_code
        # Real coupons sometimes don't apply for reasons we can't see. Like Swiggy, the cart
        # then shows the code with a ₹0 discount instead of raising.
        self._cart.coupon_failed = self._rng.random() < self._coupon_failure_rate
        return self._build_cart()

    # ── Order ─────────────────────────────────────────────────────────────────────────

    async def place_food_order(
        self,
        address_id: str,
        payment_method: str = "Cash",
        note_to_restaurant: str | None = None,
    ) -> PlacedOrder:
        tool = "place_food_order"
        self._require_address(tool, address_id)
        if payment_method != "Cash":
            raise SwiggyToolError(tool, "The mock supports Cash on Delivery only")
        if not self._cart.quantities or self._cart.restaurant_id is None:
            raise SwiggyToolError(tool, "Cart is empty")
        r = self._restaurants[self._cart.restaurant_id]
        if r["availabilityStatus"] != "OPEN":
            raise SwiggyToolError(tool, f"{r['name']} closed before the order could be placed")
        cart = self._build_cart()
        to_pay = cart.pricing.to_pay_paise
        if to_pay > CAP_PAISE:
            raise SwiggyToolError(
                tool, f"Order total ₹{_rupees(to_pay):.2f} exceeds the ₹1000 limit per order"
            )

        order_id = f"mock-order-{next(self._order_ids)}"
        self._orders.insert(
            0,
            {
                "orderId": order_id,
                "restaurantId": r["id"],
                "restaurantName": r["name"],
                "orderTotal": f"₹{_rupees(to_pay):.2f}",
                "orderStatus": TRACK_STEPS[0][0],
                "isActiveOrder": True,
                "orderedTime": datetime.now(UTC).isoformat(),
                "mockTrackStep": 0,
                "mockNoteToRestaurant": note_to_restaurant,
                "mockItems": dict(self._cart.quantities),
            },
        )
        self._cart = _CartState()  # Swiggy empties the cart once the order is placed

        if self._timeout_next_order:
            # The dangerous case: the order DID go through, but the caller sees an error.
            self._timeout_next_order = False
            raise SwiggyToolError(tool, "Upstream timeout", retryable=True)

        return PlacedOrder.model_validate(
            {
                "orderId": order_id,
                "status": "CONFIRMED",
                "normalizedStatus": "success",
                "restaurantName": r["name"],
                "totalAmount": _rupees(to_pay),
                "estimatedDelivery": f"{r['deliveryTimeMinutes']} mins",
            }
        )

    # ── Track ─────────────────────────────────────────────────────────────────────────

    async def get_food_orders(
        self, address_id: str, active_only: bool = False, order_count: int = 5
    ) -> list[OrderSummary]:
        self._require_address("get_food_orders", address_id)
        orders = [o for o in self._orders if o["isActiveOrder"] or not active_only]
        return [OrderSummary.model_validate(o) for o in orders[: min(order_count, 15)]]

    async def track_food_order(self, order_id: str | None = None) -> list[OrderTracking]:
        if order_id is None:
            targets = [o for o in self._orders if o["isActiveOrder"]]
        else:
            targets = [o for o in self._orders if o["orderId"] == order_id]
            if not targets:
                raise SwiggyToolError("track_food_order", f"Order {order_id} not found")
        # Each call reports the current status, then moves the order one step forward.
        results = []
        for order in targets:
            status, title, subtitle, eta = TRACK_STEPS[order["mockTrackStep"]]
            results.append(
                OrderTracking.model_validate(
                    {
                        "orderId": order["orderId"],
                        "title": title,
                        "subtitle": subtitle,
                        "etaText": eta,
                        "orderStatus": status,
                    }
                )
            )
            order["orderStatus"] = status
            order["isActiveOrder"] = status != "DELIVERED"
            order["mockTrackStep"] = min(order["mockTrackStep"] + 1, len(TRACK_STEPS) - 1)
        return results

    # ── Helpers ───────────────────────────────────────────────────────────────────────

    @staticmethod
    def _require_address(tool: str, address_id: str) -> None:
        if address_id not in {a["id"] for a in ADDRESSES}:
            raise SwiggyToolError(tool, f"Unknown address {address_id}")

    @staticmethod
    def _require_query(tool: str, query: str) -> str:
        q = query.strip().lower()
        if not q:
            raise SwiggyToolError(tool, "Search query cannot be empty")
        return q

    def _restaurant(self, tool: str, restaurant_id: str) -> dict[str, Any]:
        r = self._restaurants.get(restaurant_id)
        if r is None:
            raise SwiggyToolError(tool, f"Restaurant {restaurant_id} not found")
        return r

    @staticmethod
    def _find_item(r: dict[str, Any], item_id: str) -> dict[str, Any] | None:
        return next((i for c in r["categories"] for i in c["items"] if i["id"] == item_id), None)

    @staticmethod
    def _restaurant_matches(r: dict[str, Any], q: str) -> bool:
        haystack = [r["name"], *r["cuisines"]] + [
            i["name"] for c in r["categories"] for i in c["items"]
        ]
        return any(q in text.lower() for text in haystack)

    @staticmethod
    def _restaurant_card(r: dict[str, Any]) -> dict[str, Any]:
        """search_restaurants shape: the restaurant without its menu or mock settings."""
        return {k: v for k, v in r.items() if k != "categories" and not k.startswith("mock")}

    def _item_total_paise(self) -> int:
        if self._cart.restaurant_id is None:
            return 0
        r = self._restaurants[self._cart.restaurant_id]
        return sum(
            _paise(self._find_item(r, item_id)["price"]) * qty  # type: ignore[index]
            for item_id, qty in self._cart.quantities.items()
        )

    def _build_cart(self, *, with_payment_methods: bool = False) -> Cart:
        """Price the cart the way Swiggy does and return it in Swiggy's cart shape."""
        state = self._cart
        if state.restaurant_id is None or not state.quantities:
            return Cart.model_validate(
                {"items": [], "available_payment_methods": ["Cash"] if with_payment_methods else []}
            )
        r = self._restaurants[state.restaurant_id]

        items = []
        for item_id, qty in state.quantities.items():
            item = self._find_item(r, item_id)
            assert item is not None  # only known items are ever added
            line = _paise(item["price"]) * qty
            items.append(
                {
                    "menu_item_id": item_id,
                    "name": item["name"],
                    "quantity": qty,
                    "is_veg": item.get("isVeg"),
                    "in_stock": bool(item.get("inStock")),
                    "subtotal": _rupees(line),
                    "total": _rupees(line),
                    "final_price": item["price"],
                }
            )

        item_total = self._item_total_paise()
        delivery = _paise(r["mockDeliveryFee"])
        taxes = int((Decimal(item_total) * TAX_RATE).quantize(Decimal(1), ROUND_HALF_UP))
        discount = 0
        if state.coupon_code and not state.coupon_failed:
            rule = COUPONS[state.coupon_code]
            if item_total >= _paise(rule["mockMinOrder"]):
                discount = _paise(rule["mockDiscount"])
        to_pay = max(0, item_total + delivery + PACKAGING_PAISE + taxes - discount)

        return Cart.model_validate(
            {
                "cart_id": f"mock-cart-{r['id']}",
                "restaurant": {"id": r["id"], "name": r["name"]},
                "items": items,
                "pricing": {
                    "item_total": _rupees(item_total),
                    "delivery_charge": _rupees(delivery),
                    "packaging_fee": _rupees(PACKAGING_PAISE),
                    "taxes_and_charges": _rupees(taxes),
                    "to_pay": _rupees(to_pay),
                },
                "offers": {
                    "coupon_applied": state.coupon_code,
                    "coupon_discount": _rupees(discount),
                },
                "available_payment_methods": ["Cash"] if with_payment_methods else [],
            }
        )
