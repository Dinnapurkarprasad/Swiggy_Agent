"""track_orders (code): poll each placed order's status, one round per graph step.

The node loops back to itself until every order is DELIVERED/CANCELLED, sleeping
deps.poll_interval_s (≥10 s against real Swiggy) between rounds. Each round is a
checkpoint, so the dashboard can read live status with graph.aget_state(...).
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, log_node
from app.agent.state import AgentState, AgentStatus
from app.agent.tracing import traced
from app.ordering.schema import OrderOutcome
from app.ordering.track import poll_orders

NODE = "track_orders"


def _order_ids(state: AgentState) -> list[str]:
    return [
        r.swiggy_order_id
        for r in state.get("orders", [])
        if r.outcome is OrderOutcome.PLACED and r.swiggy_order_id
    ]


def make_track_orders(deps: AgentDeps) -> Node:
    async def track_orders(state: AgentState) -> AgentState:
        rounds = state.get("tracking_rounds", 0)
        if rounds > 0:
            await deps.sleep(deps.poll_interval_s)
        swiggy = traced(deps.swiggy, state["party_id"], NODE)
        ids = _order_ids(state)
        tracking = await poll_orders(swiggy, ids, state.get("tracking", {}))
        rounds += 1
        update: AgentState = {"tracking": tracking, "tracking_rounds": rounds}

        all_done = all(i in tracking and tracking[i].finished for i in ids)
        if all_done:
            if state.get("status") is AgentStatus.ORDERED:
                update["status"] = AgentStatus.DELIVERED
            log_node(state, NODE, "all delivered")
        elif rounds >= deps.max_tracking_rounds:
            if state.get("status") is AgentStatus.ORDERED:
                update["status"] = AgentStatus.TRACKING_STOPPED
            update["message"] = "Stopped tracking. Check the Swiggy app for the latest status."
            log_node(state, NODE, "tracking stopped")
        return update

    return track_orders


def route_after_track(state: AgentState, max_rounds: int) -> str:
    ids = _order_ids(state)
    tracking = state.get("tracking", {})
    if all(i in tracking and tracking[i].finished for i in ids):
        return "end"
    if state.get("tracking_rounds", 0) >= max_rounds:
        return "end"
    return "track_orders"
