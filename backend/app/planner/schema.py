"""Plan shapes: what the LLM sees, what it returns, and the final plan the host approves.

Three layers, each validated with Pydantic:

1. PlannerInput: the trimmed, pre-filtered data we send to the LLM. Guests appear only by
   id. Each dish lists `ok_for`: the guests who may safely eat it, worked out in code.
2. PlanDrafts: what the LLM returns (with_structured_output). Only choices: which
   restaurants, which dishes, which guests each dish is for. No quantities, prices or
   coupons; code owns those.
3. Plan: the final, priced plan (the PRD §8 JSON plus pricing). Built in code from a draft:
   quantities from quantities.py, orders split under the ₹1000 cap, coupons confirmed by
   the live Swiggy cart. Money is integer paise.
"""

from pydantic import BaseModel, Field

from app.planner.dish import Course, VegKind

# ── 1. What the LLM sees ─────────────────────────────────────────────────────────────────


class GuestBrief(BaseModel):
    id: str
    people: int  # the guest plus their plus-ones
    diet: str
    restrictions: list[str] = []
    allergies: list[str] = []
    other_allergy: str | None = None
    spice: str
    cuisines: list[str] = []
    fav_dish: str | None = None
    hunger: str | None = None
    dessert: bool | None = None
    beverage: str | None = None


class MenuBrief(BaseModel):
    id: str
    name: str
    price_rs: int
    course: Course
    veg: VegKind
    tags: list[str] = []  # "bestseller", "spicy", "jain", "halal", "serves 2"
    ok_for: list[str]  # guest ids who can safely eat it (checked in code)


class RestaurantBrief(BaseModel):
    id: str
    name: str
    cuisines: list[str] = []
    rating: float | None = None
    eta_min: int | None = None
    coupons: list[str] = []  # titles, for context; code picks and applies coupons
    menu: list[MenuBrief]


class PlannerInput(BaseModel):
    guests: list[GuestBrief]
    restaurants: list[RestaurantBrief]
    budget_per_person_rs: int | None = None
    host_feedback: str | None = None
    previous_errors: list[str] = []  # why the last attempt was rejected


# ── 2. What the LLM returns ──────────────────────────────────────────────────────────────


class DraftItem(BaseModel):
    menu_item_id: str = Field(description="An id from that restaurant's menu list")
    for_guests: list[str] = Field(
        min_length=1, description="Guest ids who will eat this. Each must be in ok_for."
    )


class DraftRestaurant(BaseModel):
    restaurant_id: str
    items: list[DraftItem] = Field(min_length=1)


class PlanDraft(BaseModel):
    label: str = Field(description='Short name, e.g. "Budget", "Balanced", "Max variety"')
    restaurants: list[DraftRestaurant] = Field(min_length=1)
    compromises: list[str] = Field(
        default=[], description="Preferences this plan doesn't meet, e.g. a skipped favourite"
    )


class PlanDrafts(BaseModel):
    plans: list[PlanDraft] = Field(min_length=1, max_length=3)


# ── 3. The final plan the host sees and approves ─────────────────────────────────────────


class PlannedItem(BaseModel):
    menu_item_id: str
    name: str
    qty: int = Field(ge=1)
    is_veg: bool | None
    price_paise: int  # per unit, from the menu
    for_guests: list[str]


class PlannedOrder(BaseModel):
    """One Swiggy order = one cart at one restaurant. Totals come from the live cart."""

    restaurant_id: str
    restaurant_name: str
    items: list[PlannedItem]
    coupon_code: str | None = None  # only set when the cart confirmed a discount
    item_total_paise: int
    delivery_paise: int
    packaging_paise: int
    taxes_paise: int
    discount_paise: int
    to_pay_paise: int  # what counts for the ₹1000 cap
    eta_minutes: int | None = None
    note_to_restaurant: str | None = None


class Plan(BaseModel):
    label: str
    orders: list[PlannedOrder]
    warnings: list[str] = []
    compromises: list[str] = []
    guest_dishes: dict[str, list[str]] = {}  # guest id → dish names (per-guest view)
    total_paise: int
    savings_paise: int  # sum of discounts the carts confirmed
    delivery_fees_paise: int
    cost_per_person_paise: int

    @property
    def order_count(self) -> int:
        return len(self.orders)
