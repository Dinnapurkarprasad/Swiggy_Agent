"""generate_plans (LLM): the only node that calls the LLM.

It builds PlannerInput from data code already filtered and sorted (planner/catalog.py):
guests by id with their constraints, and per restaurant a trimmed menu where each dish
lists the guests it is safe for. The LLM returns PlanDrafts (structured output). It gets
no tools, and its choices are checked again by validate_plans.

On a retry, the previous validation errors go back in `previous_errors`; after "Regenerate",
the host's words go in `host_feedback`.
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, log, log_node
from app.agent.state import AgentState
from app.planner.catalog import guest_for_llm, restaurant_for_llm
from app.planner.schema import PlannerInput

NODE = "generate_plans"


def build_planner_input(state: AgentState) -> PlannerInput:
    guests = state["guests"]
    budget = state.get("budget_per_person_paise")
    return PlannerInput(
        guests=[guest_for_llm(g) for g in guests],
        restaurants=[restaurant_for_llm(c, guests) for c in state["catalogs"].values()],
        budget_per_person_rs=round(budget / 100) if budget else None,
        host_feedback=state.get("host_feedback"),
        previous_errors=state.get("errors", []),
    )


def make_generate_plans(deps: AgentDeps) -> Node:
    async def generate_plans(state: AgentState) -> AgentState:
        attempts = state.get("attempts", 0) + 1
        try:
            drafts = await deps.planner(build_planner_input(state))
        except Exception as exc:  # any provider or parsing error counts as a failed attempt
            log.warning(
                "planner failed",
                extra={
                    "party_id": state.get("party_id"),
                    "node": NODE,
                    "status": type(exc).__name__,
                },
            )
            return {
                "drafts": [],
                "attempts": attempts,
                "errors": ["The planner's answer couldn't be read; return valid plans."],
            }
        log_node(state, NODE, f"{len(drafts.plans)} drafts")
        return {"drafts": drafts.plans, "attempts": attempts}

    return generate_plans
