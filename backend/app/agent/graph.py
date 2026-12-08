"""The party agent as a LangGraph state graph (PRD §7).

    START
      → aggregate_responses        code: party summary
      → discover_restaurants       code: search Swiggy, keep OPEN, rank
      → fetch_menus_and_coupons    code: menus, dish facts, coupons, rank again
      → generate_plans             LLM: pick dishes (structured output, no tools)
      → validate_plans             code: safety, coverage, cart pricing, ≤ ₹1000
            ↺ generate_plans        when no plan is valid (max 2 retries)
      → host_approval              interrupt: approve / regenerate / cancel
            ↺ generate_plans        on "regenerate" with the host's feedback
      → place_orders ↺             code: one order per step, stop on failure
      → track_orders ↺             code: poll every ≥10 s until delivered
      → END

Any node can end the run early with a status and a message for the host (no guests, no
address, no restaurants, no valid plan, cancelled, order failed).

Usage:
    graph = build_graph(AgentDeps(swiggy=get_swiggy_client(), planner=get_plan_generator()),
                        checkpointer=memory_checkpointer())
    config = run_config(party_id)
    await graph.ainvoke(initial_state(...), config)          # runs until host_approval
    await graph.ainvoke(Command(resume={"action": "approve", "plan_index": 0}), config)
"""

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import RunnableConfig

from app.agent.deps import AgentDeps
from app.agent.nodes.aggregate import make_aggregate_responses
from app.agent.nodes.approval import make_host_approval, route_after_approval
from app.agent.nodes.discover import make_discover_restaurants
from app.agent.nodes.generate import make_generate_plans
from app.agent.nodes.menus import make_fetch_menus_and_coupons
from app.agent.nodes.ordering import make_place_orders, route_after_place
from app.agent.nodes.tracking import make_track_orders, route_after_track
from app.agent.nodes.validate import make_validate_plans, route_after_validate
from app.agent.state import AgentState, AgentStatus
from app.planner.guests import GuestProfile

# place_orders and track_orders loop one step at a time, so a run can take many steps.
RECURSION_LIMIT = 1000


def _continue_unless(*stop: AgentStatus):  # type: ignore[no-untyped-def]
    """Route to the next node unless the last node ended the run with one of these statuses."""

    def route(state: AgentState) -> str:
        return "end" if state.get("status") in stop else "next"

    return route


def build_graph(
    deps: AgentDeps, checkpointer: BaseCheckpointSaver[Any] | None = None
) -> CompiledStateGraph[AgentState, None, AgentState, AgentState]:
    g = StateGraph(AgentState)
    g.add_node("aggregate_responses", make_aggregate_responses(deps))
    g.add_node("discover_restaurants", make_discover_restaurants(deps))
    g.add_node("fetch_menus_and_coupons", make_fetch_menus_and_coupons(deps))
    g.add_node("generate_plans", make_generate_plans(deps))
    g.add_node("validate_plans", make_validate_plans(deps))
    g.add_node("host_approval", make_host_approval(deps))
    g.add_node("place_orders", make_place_orders(deps))
    g.add_node("track_orders", make_track_orders(deps))

    g.add_edge(START, "aggregate_responses")
    g.add_conditional_edges(
        "aggregate_responses",
        _continue_unless(AgentStatus.NO_GUESTS),
        {"next": "discover_restaurants", "end": END},
    )
    g.add_conditional_edges(
        "discover_restaurants",
        _continue_unless(AgentStatus.NEEDS_ADDRESS, AgentStatus.NO_RESTAURANTS),
        {"next": "fetch_menus_and_coupons", "end": END},
    )
    g.add_conditional_edges(
        "fetch_menus_and_coupons",
        _continue_unless(AgentStatus.NO_RESTAURANTS),
        {"next": "generate_plans", "end": END},
    )
    g.add_edge("generate_plans", "validate_plans")
    g.add_conditional_edges(
        "validate_plans",
        route_after_validate,
        {"host_approval": "host_approval", "generate_plans": "generate_plans", "end": END},
    )
    g.add_conditional_edges(
        "host_approval",
        route_after_approval,
        {
            "place_orders": "place_orders",
            "generate_plans": "generate_plans",
            "host_approval": "host_approval",
            "end": END,
        },
    )
    g.add_conditional_edges(
        "place_orders",
        route_after_place,
        {"place_orders": "place_orders", "track_orders": "track_orders", "end": END},
    )
    g.add_conditional_edges(
        "track_orders",
        lambda state: route_after_track(state, deps.max_tracking_rounds),
        {"track_orders": "track_orders", "end": END},
    )
    return g.compile(checkpointer=checkpointer)


def initial_state(
    party_id: str,
    guests: list[GuestProfile],
    address_id: str | None = None,
    budget_per_person_paise: int | None = None,
) -> AgentState:
    return {
        "party_id": party_id,
        "guests": guests,
        "address_id": address_id,
        "budget_per_person_paise": budget_per_person_paise,
    }


def run_config(party_id: str) -> RunnableConfig:
    """One checkpoint thread per party, so approve/regenerate resume the right run."""
    return {"configurable": {"thread_id": party_id}, "recursion_limit": RECURSION_LIMIT}
