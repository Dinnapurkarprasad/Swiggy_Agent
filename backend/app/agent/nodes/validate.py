"""validate_plans (code): hard checks, pricing in the live cart, and sorting.

For each draft from the LLM:
1. check_draft(): ids exist, in stock, diet and allergy safety, every guest has a main.
2. build_plan(): quantities from fixed rules, orders split under ₹1000, coupons tried and
   confirmed by the cart, totals read from the cart.
3. check_priced_plan(): every order ≤ ₹1000, savings only from confirmed discounts.

Valid plans are sorted in code: fewer orders first (fewer delivery fees, food arrives
together), then cheaper. If none is valid, the errors go back to generate_plans, at most
MAX_RETRIES times (PRD §7).
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, address_of, log_node
from app.agent.state import AgentState, AgentStatus
from app.agent.tracing import traced
from app.planner.build import PlanBuildError, PricedCart, build_plan
from app.planner.schema import Plan
from app.planner.validate import check_draft, check_priced_plan

NODE = "validate_plans"
MAX_RETRIES = 2  # so at most 3 LLM calls per round


def make_validate_plans(deps: AgentDeps) -> Node:
    async def validate_plans(state: AgentState) -> AgentState:
        swiggy = traced(deps.swiggy, state["party_id"], NODE)
        guests = state["guests"]
        catalogs = state["catalogs"]
        errors: list[str] = list(state.get("errors", [])) if not state.get("drafts") else []
        plans: list[Plan] = []
        price_cache: dict[tuple[str, tuple[tuple[str, int], ...]], PricedCart] = {}

        for draft in state.get("drafts", []):
            report = check_draft(draft, catalogs, guests)
            if not report.ok:
                errors.extend(report.errors)
                continue
            try:
                plan = await build_plan(
                    draft,
                    catalogs,
                    guests,
                    swiggy,
                    address_of(state),
                    warnings=report.warnings,
                    compromises=report.compromises,
                    budget_per_person_paise=state.get("budget_per_person_paise"),
                    price_cache=price_cache,
                )
            except PlanBuildError as exc:
                errors.append(f"{draft.label}: {exc}")
                continue
            priced_errors = check_priced_plan(plan)
            if priced_errors:
                errors.extend(priced_errors)
                continue
            plans.append(plan)

        plans.sort(key=lambda p: (p.order_count, p.total_paise))
        if plans:
            log_node(state, NODE, f"{len(plans)} valid")
            return {
                "plans": plans,
                "errors": errors,
                "status": AgentStatus.AWAITING_APPROVAL,
                "message": None,
            }
        out_of_tries = state.get("attempts", 0) > MAX_RETRIES
        log_node(state, NODE, "no valid plan" + (", giving up" if out_of_tries else ", retrying"))
        update: AgentState = {"plans": [], "errors": errors}
        if out_of_tries:
            update["status"] = AgentStatus.NO_VALID_PLAN
            update["message"] = "Couldn't build a plan that fits everyone. Try again or change it."
        return update

    return validate_plans


def route_after_validate(state: AgentState) -> str:
    if state.get("plans"):
        return "host_approval"
    if state.get("status") is AgentStatus.NO_VALID_PLAN:
        return "end"
    return "generate_plans"
