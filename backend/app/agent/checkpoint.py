"""Checkpointing: how the graph's state is saved between steps.

The graph pauses at host_approval until the host answers, which can take hours. A
checkpointer saves the state after every step under a thread id (we use the party id), so
the API can resume the run later, even after a restart.

- Tests and local runs: InMemorySaver (lost when the process stops).
- Production: LangGraph's Postgres checkpointer on the same database (next PR, with the
  approve/regenerate endpoints). Pass it to build_graph() with the same serializer.

The serializer only rebuilds the classes listed below from a checkpoint. LangGraph warns
about (and will soon block) any other class, which protects against loading arbitrary
types from storage.
"""

from enum import Enum

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from pydantic import BaseModel

from app.agent.state import AgentStatus, HostDecision
from app.models import enums
from app.ordering.schema import OrderOutcome, OrderResult, TrackingUpdate
from app.planner.catalog import CatalogItem, CouponInfo, RestaurantCatalog, RestaurantOption
from app.planner.dish import Course, DishFacts, Meat, VegKind
from app.planner.guests import GuestProfile
from app.planner.schema import (
    DraftItem,
    DraftRestaurant,
    Plan,
    PlanDraft,
    PlannedItem,
    PlannedOrder,
)
from app.schemas.party import PartySummary

STATE_TYPES: list[type[BaseModel] | type[Enum]] = [
    AgentStatus,
    HostDecision,
    GuestProfile,
    PartySummary,
    RestaurantOption,
    RestaurantCatalog,
    CatalogItem,
    CouponInfo,
    DishFacts,
    VegKind,
    Course,
    Meat,
    PlanDraft,
    DraftRestaurant,
    DraftItem,
    Plan,
    PlannedOrder,
    PlannedItem,
    OrderResult,
    OrderOutcome,
    TrackingUpdate,
    *(
        value
        for value in vars(enums).values()
        if isinstance(value, type)
        and issubclass(value, Enum)
        and value.__module__ == enums.__name__
    ),
]


def state_serializer() -> JsonPlusSerializer:
    return JsonPlusSerializer(
        allowed_msgpack_modules=[(t.__module__, t.__name__) for t in STATE_TYPES]
    )


def memory_checkpointer() -> InMemorySaver:
    return InMemorySaver(serde=state_serializer())
