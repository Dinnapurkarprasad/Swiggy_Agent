"""discover_restaurants (code): search Swiggy and shortlist open restaurants.

Which queries to run and which restaurants to keep are decided in Python
(planner/catalog.py): queries come from the party's cuisines, favourite dishes and Jain
guests; results are deduped, CLOSED ones dropped, and sorted by cuisine match, rating and
delivery time. Calls go one at a time (Swiggy asks for no bursts).
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, log_node
from app.agent.state import AgentState, AgentStatus
from app.agent.tracing import traced
from app.planner.catalog import search_queries, shortlist_restaurants
from app.swiggy.client import SwiggyToolError
from app.swiggy.models import Restaurant

NODE = "discover_restaurants"


def make_discover_restaurants(deps: AgentDeps) -> Node:
    async def discover_restaurants(state: AgentState) -> AgentState:
        swiggy = traced(deps.swiggy, state["party_id"], NODE)
        guests = state["guests"]

        address_id = state.get("address_id")
        if not address_id:
            book = await swiggy.get_addresses()
            if book.resolution.needs_user_clarification or not book.resolution.default_address_id:
                log_node(state, NODE, AgentStatus.NEEDS_ADDRESS)
                return {
                    "status": AgentStatus.NEEDS_ADDRESS,
                    "message": "Pick the delivery address for this party first.",
                }
            address_id = book.resolution.default_address_id

        found: list[Restaurant] = []
        for query in search_queries(guests):
            try:
                result = await swiggy.search_restaurants(query, address_id)
            except SwiggyToolError:
                continue  # one failed search shouldn't stop the others
            found.extend(result.restaurants)

        restaurants = shortlist_restaurants(found, guests)
        if not restaurants:
            log_node(state, NODE, AgentStatus.NO_RESTAURANTS)
            return {
                "address_id": address_id,
                "restaurants": [],
                "status": AgentStatus.NO_RESTAURANTS,
                "message": "No open restaurants matched the party's cuisines right now.",
            }
        log_node(state, NODE, "ok")
        return {"address_id": address_id, "restaurants": restaurants}

    return discover_restaurants
