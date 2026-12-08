"""Small helpers shared by nodes."""

from collections.abc import Awaitable, Callable

from app.agent.state import AgentState
from app.log import get_logger

log = get_logger("app.agent")

# A node takes the state and returns only the keys it changed.
Node = Callable[[AgentState], Awaitable[AgentState]]


def log_node(state: AgentState, node: str, status: str) -> None:
    """One structured line per node run: party_id, node, outcome. No guest details."""
    log.info("node done", extra={"party_id": state.get("party_id"), "node": node, "status": status})


def address_of(state: AgentState) -> str:
    address_id = state.get("address_id")
    if not address_id:
        raise RuntimeError("address_id missing: discover_restaurants should have set it")
    return address_id
