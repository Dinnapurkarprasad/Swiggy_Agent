"""Typed shapes of what the Swiggy Food MCP tools return (and the one thing we send).

Source of truth: https://mcp.swiggy.com/builders/docs/reference/food/ (read 2026-12-02).

Conventions:
- Python field names are snake_case. Swiggy's camelCase names (deliveryTimeMinutes) are
  accepted automatically via the camelCase alias generator; Swiggy's snake_case names
  (item_total) match the field names directly.
- Money is integer paise. Swiggy sends rupees; `Paise` converts at the boundary.
- Only fields the app uses are declared. Everything else (including the host's phone number
  in get_addresses) is dropped on parse, so it never reaches the agent, the LLM or the logs.
- Each model is the tool's payload *inside* Swiggy's {"success", "data"} envelope; unwrapping
  the envelope is the real client's job.
"""

from decimal import Decimal, InvalidOperation
from typing import Annotated, Any

from pydantic import AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

# ── Reusable field types ─────────────────────────────────────────────────────────────────


def _rupees_to_paise(value: Any) -> Any:
    """640 → 64000, 640.5 → 64050, "₹1,240" → 124000. Anything else is left for int to reject."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, str):
        value = value.replace("₹", "").replace(",", "").strip()
    try:
        return int((Decimal(str(value)) * 100).quantize(Decimal(1)))
    except (InvalidOperation, ValueError):
        return value


def _to_flag(value: Any) -> Any:
    """Swiggy sends stock/veg flags as true/false, 0/1, or even 2+ (a stock count) → bool."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return value > 0
    return value


Paise = Annotated[int, BeforeValidator(_rupees_to_paise)]
Flag = Annotated[bool, BeforeValidator(_to_flag)]


class SwiggyModel(BaseModel):
    """Base for every Swiggy payload: accept camelCase or snake_case, ignore unknown fields."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_alias=True,
        validate_by_name=True,
        extra="ignore",
    )


# ── get_addresses ────────────────────────────────────────────────────────────────────────


class Address(SwiggyModel):
    id: str
    address_line: str
    address_category: str | None = None  # "Home", "Work", ...
    address_tag: str | None = None


class AddressResolution(SwiggyModel):
    default_address_id: str | None = None
    resolution_source: str | None = None
    needs_user_clarification: bool = False


class AddressBook(SwiggyModel):
    addresses: list[Address] = []
    resolution: AddressResolution = AddressResolution()


# ── search_restaurants ───────────────────────────────────────────────────────────────────


class Restaurant(SwiggyModel):
    id: str
    name: str
    cuisines: list[str] = []
    avg_rating: float | None = None
    area_name: str | None = None
    distance_km: float | None = None
    delivery_time_minutes: int | None = None
    veg: bool | None = None  # pure-veg restaurant
    availability_status: str | None = None  # "OPEN" | "CLOSED" | "UNAVAILABLE"

    @property
    def is_open(self) -> bool:
        # The docs say to recommend only restaurants marked OPEN; missing status = not open.
        return self.availability_status == "OPEN"


class RestaurantSearch(SwiggyModel):
    restaurants: list[Restaurant] = []
    has_more: bool = False
    next_offset: int | str | None = None


# ── get_restaurant_menu / search_menu ────────────────────────────────────────────────────


class MenuItem(SwiggyModel):
    # get_restaurant_menu calls it "id", search_menu calls it "menu_item_id".
    id: str = Field(validation_alias=AliasChoices("id", "menu_item_id", "menuItemId"))
    name: str
    description: str | None = None
    price_paise: Paise | None = Field(default=None, validation_alias="price")
    # None = Swiggy didn't say. Treat as unknown (warn), never as safe.
    is_veg: Flag | None = Field(default=None, validation_alias=AliasChoices("isVeg", "is_veg"))
    in_stock: Flag = Field(default=False, validation_alias=AliasChoices("inStock", "in_stock"))
    has_variants: bool = False
    has_addons: bool = False
    is_bestseller: bool = False
    # Filled by search_menu (dish carries its restaurant) or by us when flattening a menu.
    restaurant_id: str | None = Field(
        default=None, validation_alias=AliasChoices("restaurant_id", "restaurantId")
    )
    restaurant_name: str | None = Field(
        default=None, validation_alias=AliasChoices("restaurant_name", "restaurantName")
    )
    category: str | None = None


class MenuCategory(SwiggyModel):
    title: str
    items: list[MenuItem] = []
    has_more_items: bool = False  # Swiggy shows max 10 dishes per category

    @model_validator(mode="before")
    @classmethod
    def _flatten_subcategories(cls, data: Any) -> Any:
        """Nested categories ({subcategories: [{items}]}) become one flat item list."""
        if isinstance(data, dict) and "items" not in data and "subcategories" in data:
            items = [item for sub in data["subcategories"] for item in sub.get("items", [])]
            return {**data, "items": items}
        return data


class MenuRestaurant(SwiggyModel):
    id: str
    name: str
    area_name: str | None = None
    cuisines: list[str] = []
    is_open: bool | None = None
    delivery_time_minutes: int | None = Field(default=None, validation_alias="deliveryTime")


class RestaurantMenu(SwiggyModel):
    restaurant: MenuRestaurant
    categories: list[MenuCategory] = []
    page: int = 1
    has_more: bool = False  # more *category* pages exist

    @property
    def items(self) -> list[MenuItem]:
        """Every dish on this page, tagged with its category and restaurant."""
        return [
            item.model_copy(
                update={
                    "category": category.title,
                    "restaurant_id": item.restaurant_id or self.restaurant.id,
                    "restaurant_name": item.restaurant_name or self.restaurant.name,
                }
            )
            for category in self.categories
            for item in category.items
        ]


class MenuSearch(SwiggyModel):
    items: list[MenuItem] = []
    has_more: bool = False
    next_offset: int | None = None


# ── update_food_cart / get_food_cart / apply_food_coupon ─────────────────────────────────


class CartItemInput(SwiggyModel):
    """What we SEND to update_food_cart. MVP: no variants or add-ons."""

    menu_item_id: str
    quantity: int = Field(ge=1)


class CartItem(SwiggyModel):
    menu_item_id: str
    name: str
    quantity: int
    is_veg: Flag | None = None
    in_stock: Flag = True
    total_paise: Paise = Field(validation_alias="total")


class CartPricing(SwiggyModel):
    # update/get_food_cart and apply_food_coupon name some fields differently; accept both.
    item_total_paise: Paise = Field(default=0, validation_alias="item_total")
    delivery_paise: Paise = Field(
        default=0, validation_alias=AliasChoices("delivery_charge", "delivery_fee")
    )
    packaging_paise: Paise = Field(default=0, validation_alias="packaging_fee")
    taxes_paise: Paise = Field(
        default=0, validation_alias=AliasChoices("taxes_and_charges", "taxes")
    )
    # The number that counts for the ₹1000 cap: after coupon, including fees.
    to_pay_paise: Paise = Field(default=0, validation_alias="to_pay")


class CartOffers(SwiggyModel):
    coupon_applied: str | None = None
    coupon_discount_paise: Paise = Field(default=0, validation_alias="coupon_discount")


class CartRestaurant(SwiggyModel):
    id: str | None = None
    name: str | None = None


class Cart(SwiggyModel):
    cart_id: str | None = None
    restaurant: CartRestaurant | None = None
    items: list[CartItem] = []
    pricing: CartPricing = CartPricing()
    offers: CartOffers = CartOffers()
    available_payment_methods: list[str] = []

    @property
    def coupon_is_applied(self) -> bool:
        # Swiggy may name an auto-suggested coupon with discount 0; that is NOT applied.
        return bool(self.offers.coupon_applied) and self.offers.coupon_discount_paise > 0


# ── fetch_food_coupons ───────────────────────────────────────────────────────────────────


class Coupon(SwiggyModel):
    code: str = Field(validation_alias="id")  # the coupon's id IS its code
    applicable: bool = False
    title: str | None = None
    subtitle: str | None = None
    description: str | None = None


# ── place_food_order ─────────────────────────────────────────────────────────────────────


class PlacedOrder(SwiggyModel):
    order_id: str | None = None
    status: str  # COD: usually "CONFIRMED". UPI: "PENDING_PAYMENT" (not placed yet!)
    normalized_status: str | None = None  # "success" | "pending"
    restaurant_name: str | None = None
    total_paise: Paise | None = Field(default=None, validation_alias="totalAmount")
    estimated_delivery: str | None = None


# ── get_food_orders / track_food_order ───────────────────────────────────────────────────


class OrderSummary(SwiggyModel):
    order_id: str
    restaurant_id: str
    restaurant_name: str
    order_total: str  # display text from Swiggy; exact format undocumented, so not parsed
    order_status: str
    is_active_order: bool = False
    ordered_time: str | None = None


class OrderTracking(SwiggyModel):
    order_id: str
    title: str
    subtitle: str
    eta_text: str | None = None
    order_status: str
    progress_percentage: str | None = None
