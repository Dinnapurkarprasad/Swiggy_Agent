"""host_approval (interrupt): pause until the host approves, regenerates or cancels.

`interrupt()` stops the graph and saves the state in the checkpointer. The API shows the
plans; when the host decides, the API resumes the same thread with
`Command(resume={"action": "approve", "plan_index": 0})` (or "regenerate" with feedback, or
"cancel"). Nothing is ordered without that approval.

On resume LangGraph re-runs this node from the top, and interrupt() returns the host's
answer instead of pausing. Everything before interrupt() must therefore be side-effect free.
"""

from langgraph.types import interrupt
from pydantic import ValidationError

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, log_node
from app.agent.state import AgentState, AgentStatus, HostDecision

NODE = "host_approval"


def make_host_approval(deps: AgentDeps) -> Node:
    async def host_approval(state: AgentState) -> AgentState:
        plans = state["plans"]
        answer = interrupt(
            {
                "summary": state["summary"].model_dump(mode="json"),
                "plans": [p.model_dump(mode="json") for p in plans],
                "message": state.get("message"),
            }
        )
        try:
            decision = HostDecision.model_validate(answer)
        except ValidationError:
            return {"decision": None, "message": "That choice wasn't understood. Pick again."}

        if decision.action == "approve":
            index = decision.plan_index
            if index is None or not 0 <= index < len(plans):
                return {"decision": None, "message": "Pick one of the plans shown."}
            log_node(state, NODE, "approved")
            return {
                "decision": decision,
                "approved_plan": plans[index],
                "orders": [],
                "status": AgentStatus.ORDERING,
                "message": None,
            }
        if decision.action == "regenerate":
            log_node(state, NODE, "regenerate")
            return {
                "decision": decision,
                "host_feedback": decision.feedback,
                "attempts": 0,
                "errors": [],
                "status": AgentStatus.PLANNING,
                "message": None,
            }
        log_node(state, NODE, "cancelled")
        return {"decision": decision, "status": AgentStatus.CANCELLED, "message": None}

    return host_approval


def route_after_approval(state: AgentState) -> str:
    decision = state.get("decision")
    if decision is None:
        return "host_approval"  # ask again
    return {"approve": "place_orders", "regenerate": "generate_plans"}.get(decision.action, "end")
