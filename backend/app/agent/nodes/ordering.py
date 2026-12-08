"""place_orders (code): place the approved plan's orders, one per graph step.

Each step places the next order with ordering/place.py and saves the result in the state,
so a placed order is checkpointed before the next one starts. After the first order that
isn't placed, the rest are skipped and the host gets a clear message: what was placed,
which guests are still without food, and which shortlisted restaurants could feed them
(§3.7). Nothing is re-planned or re-ordered automatically.
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, address_of, log_node
from app.agent.state import AgentState, AgentStatus
from app.agent.tracing import traced
from app.log import get_logger
from app.ordering.place import place_one_order, skipped_result
from app.ordering.schema import OrderOutcome, OrderResult
from app.planner.catalog import covered_guests

NODE = "place_orders"
log = get_logger("app.agent")


def _host_message(state: AgentState, results: list[OrderResult]) -> tuple[AgentStatus, str | None]:
    placed = [r for r in results if r.outcome is OrderOutcome.PLACED]
    problem = next((r for r in results if r.outcome is not OrderOutcome.PLACED), None)
    if problem is None:
        return AgentStatus.ORDERED, None

    names = {g.id: g.name for g in state["guests"]}
    hungry_ids = sorted(
        {g for r in results if r.outcome is not OrderOutcome.PLACED for g in r.for_guests}
        - {g for r in placed for g in r.for_guests}
    )
    hungry = ", ".join(names.get(g, g) for g in hungry_ids) or "nobody"
    parts = [f"The order at {problem.restaurant_name} wasn't placed: {problem.error}."]
    if problem.outcome is OrderOutcome.UNCERTAIN:
        parts.append("Check your Swiggy app before ordering again.")
    if placed:
        parts.append(f"{len(placed)} order(s) were placed.")
    parts.append(f"Still without food: {hungry}.")
    guests = [g for g in state["guests"] if g.id in hungry_ids]
    options = [
        c.restaurant.name
        for c in state.get("catalogs", {}).values()
        if c.restaurant.id != problem.restaurant_id
        and guests
        and {g.id for g in guests} <= covered_guests(c, guests)
    ]
    if options:
        parts.append(f"These restaurants could feed them: {', '.join(options[:3])}.")
    status = AgentStatus.PARTIAL_FAILURE if placed else AgentStatus.ORDER_FAILED
    return status, " ".join(parts)


def make_place_orders(deps: AgentDeps) -> Node:
    async def place_orders(state: AgentState) -> AgentState:
        plan = state["approved_plan"]
        if plan is None:
            raise RuntimeError("place_orders runs only after the host approved a plan")
        results = list(state.get("orders", []))
        index = len(results)
        stopped = any(r.outcome is not OrderOutcome.PLACED for r in results)
        swiggy = traced(deps.swiggy, state["party_id"], NODE)

        if stopped:
            results += [skipped_result(o, i) for i, o in enumerate(plan.orders) if i >= index]
        else:
            result = await place_one_order(swiggy, plan.orders[index], index, address_of(state))
            log.info(
                "order result",
                extra={
                    "party_id": state["party_id"],
                    "node": NODE,
                    "order_id": result.swiggy_order_id,
                    "status": result.outcome,
                },
            )
            results.append(result)

        if len(results) < len(plan.orders):
            return {"orders": results}  # loop back for the next order
        status, message = _host_message(state, results)
        if not any(r.outcome is OrderOutcome.UNCERTAIN for r in results):
            await swiggy.flush_food_cart()  # leave the host's cart empty
        log_node(state, NODE, status)
        return {"orders": results, "status": status, "message": message, "tracking_rounds": 0}

    return place_orders


def route_after_place(state: AgentState) -> str:
    plan = state["approved_plan"]
    results = state.get("orders", [])
    if plan is not None and len(results) < len(plan.orders):
        return "place_orders"
    if any(r.outcome is OrderOutcome.PLACED for r in results):
        return "track_orders"
    return "end"
