"""The agent's state: one TypedDict that every node reads and updates.

LangGraph passes the state to each node; a node returns only the keys it changed. With a
checkpointer, the state is saved after every step, so the run can pause at host_approval
(for hours) and resume later, even in another process. The thread id is the party id.

Values are Pydantic models, registered in checkpoint.py so they deserialize safely.
"""

from enum import StrEnum
from typing import Literal, TypedDict

from pydantic import BaseModel

from app.ordering.schema import OrderResult, TrackingUpdate
from app.planner.catalog import RestaurantCatalog, RestaurantOption
from app.planner.guests import GuestProfile
from app.planner.schema import Plan, PlanDraft
from app.schemas.party import PartySummary


class AgentStatus(StrEnum):
    PLANNING = "planning"
    NO_GUESTS = "no_guests"  # nobody has answered yet
    NEEDS_ADDRESS = "needs_address"  # no delivery address chosen; host must pick one
    NO_RESTAURANTS = "no_restaurants"  # nothing open nearby can feed every guest
    NO_VALID_PLAN = "no_valid_plan"  # the LLM couldn't produce a valid plan in 3 tries
    AWAITING_APPROVAL = "awaiting_approval"
    CANCELLED = "cancelled"
    ORDERING = "ordering"
    ORDERED = "ordered"  # every order placed; tracking
    PARTIAL_FAILURE = "partial_failure"  # some orders placed, then one failed
    ORDER_FAILED = "order_failed"  # the first order failed; nothing placed
    DELIVERED = "delivered"
    TRACKING_STOPPED = "tracking_stopped"  # gave up polling; check the Swiggy app


class HostDecision(BaseModel):
    """What the host sends to resume the graph at host_approval."""

    action: Literal["approve", "regenerate", "cancel"]
    plan_index: int | None = None  # which plan to approve (index into state["plans"])
    feedback: str | None = None  # for regenerate: "cheaper", "more biryani"


class AgentState(TypedDict, total=False):
    # ── Input (set by the API when the host clicks "Generate plan") ──
    party_id: str
    address_id: str | None
    guests: list[GuestProfile]
    budget_per_person_paise: int | None

    # ── Built along the way ──
    summary: PartySummary
    restaurants: list[RestaurantOption]  # shortlisted, OPEN only
    catalogs: dict[str, RestaurantCatalog]  # restaurant id → full menu + coupons
    drafts: list[PlanDraft]  # last LLM output
    plans: list[Plan]  # validated, priced, sorted (fewest orders first)
    errors: list[str]  # why the last drafts were rejected (sent back to the LLM)
    attempts: int  # generate_plans calls since the last host feedback
    host_feedback: str | None
    decision: HostDecision | None
    approved_plan: Plan | None
    orders: list[OrderResult]
    tracking: dict[str, TrackingUpdate]  # Swiggy order id → latest status
    tracking_rounds: int

    # ── For the host dashboard ──
    status: AgentStatus
    message: str | None  # a plain-language line for the host when something needs them
