"""Results of placing and tracking orders."""

from enum import StrEnum

from pydantic import BaseModel


class OrderOutcome(StrEnum):
    PLACED = "placed"
    FAILED = "failed"  # Swiggy refused it, or the price changed; nothing was placed
    UNCERTAIN = "uncertain"  # an error AND we couldn't check get_food_orders: host must look
    SKIPPED = "skipped"  # not attempted because an earlier order failed


class OrderResult(BaseModel):
    index: int  # position in the approved plan's orders
    restaurant_id: str
    restaurant_name: str
    outcome: OrderOutcome
    swiggy_order_id: str | None = None
    to_pay_paise: int | None = None
    for_guests: list[str] = []
    error: str | None = None
    # True when place_food_order reported an error but get_food_orders showed the order
    # went through. We never retried it, so there is no duplicate.
    recovered_after_error: bool = False


class TrackingUpdate(BaseModel):
    order_id: str
    status: str
    title: str
    subtitle: str
    eta_text: str | None = None

    @property
    def finished(self) -> bool:
        return self.status in FINISHED_STATUSES


FINISHED_STATUSES = frozenset({"DELIVERED", "CANCELLED"})
