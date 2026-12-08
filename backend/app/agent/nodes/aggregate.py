"""aggregate_responses (code): turn guest answers into a party summary and reset planning.

The summary is what the host sees at the top of the plan page (headcount, diet split,
allergies, cuisines). It reuses the same summarize() as the host dashboard.
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, log_node
from app.agent.state import AgentState, AgentStatus
from app.planner.summary import summarize

NODE = "aggregate_responses"


def make_aggregate_responses(deps: AgentDeps) -> Node:
    async def aggregate_responses(state: AgentState) -> AgentState:
        guests = state.get("guests", [])
        if not guests:
            log_node(state, NODE, AgentStatus.NO_GUESTS)
            return {
                "status": AgentStatus.NO_GUESTS,
                "message": "No guest has filled the form yet.",
            }
        log_node(state, NODE, "ok")
        return {
            "summary": summarize(guests),
            "status": AgentStatus.PLANNING,
            "attempts": 0,
            "errors": [],
            "host_feedback": None,
            "message": None,
        }

    return aggregate_responses
