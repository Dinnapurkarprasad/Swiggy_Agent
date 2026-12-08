"""Request/response models for the agent endpoints (host dashboard: plans and orders)."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.agent.state import AgentStatus
from app.ordering.schema import OrderResult, TrackingUpdate
from app.planner.schema import Plan
from app.schemas.party import PartySummary


class GenerateRequest(BaseModel):
    """Body of POST /host/parties/{id}/plans/generate."""

    # A Swiggy saved-address id from GET /host/swiggy/addresses. Optional: without it the
    # agent uses Swiggy's default address, or stops and asks if there are several.
    address_id: str | None = Field(default=None, max_length=64)


class RegenerateRequest(BaseModel):
    feedback: str | None = Field(default=None, max_length=300)


class GuestRef(BaseModel):
    """Maps the agent's guest ids (g1, g2...) to names, for the host only."""

    id: str
    name: str
    headcount: int


class AgentRunOut(BaseModel):
    """Everything the dashboard needs to draw the agent: progress, plans, orders."""

    run_id: str
    status: AgentStatus | None
    running: bool  # a node is executing right now; keep polling
    awaiting_decision: bool  # paused at host_approval: approve / regenerate / cancel
    current_node: str | None
    completed_nodes: list[str]
    attempts: int  # planner tries in the current round
    message: str | None  # plain-language line from the agent
    error: str | None  # the run crashed
    host_feedback: str | None
    summary: PartySummary | None
    guests: list[GuestRef]
    plans: list[Plan]
    approved_plan: Plan | None
    orders: list[OrderResult]
    tracking: list[TrackingUpdate]
    started_at: datetime
    updated_at: datetime


class AddressOut(BaseModel):
    id: str
    label: str  # "Home", "Work", ...
    line: str


class AddressBookOut(BaseModel):
    addresses: list[AddressOut]
    default_address_id: str | None
