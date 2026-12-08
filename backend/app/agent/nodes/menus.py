"""fetch_menus_and_coupons (code): read each shortlisted restaurant's menu and coupons.

Menus are paged by Swiggy (8 categories per page); we read up to MAX_MENU_PAGES. Each dish
is analysed once (planner/dish.py: veg kind, allergens, Jain/halal, course). Restaurants
that can't give any guest a main are dropped, and the rest ranked (planner/catalog.py).

If some guest can't be fed by ANY open restaurant, we stop here and tell the host, instead
of asking the LLM to do the impossible three times.
"""

from app.agent.deps import AgentDeps
from app.agent.nodes.common import Node, address_of, log_node
from app.agent.state import AgentState, AgentStatus
from app.agent.tracing import traced
from app.planner.catalog import (
    CatalogItem,
    CouponInfo,
    RestaurantCatalog,
    covered_guests,
    rank_catalogs,
)
from app.swiggy.client import SwiggyToolError

NODE = "fetch_menus_and_coupons"
MAX_MENU_PAGES = 3


def make_fetch_menus_and_coupons(deps: AgentDeps) -> Node:
    async def fetch_menus_and_coupons(state: AgentState) -> AgentState:
        swiggy = traced(deps.swiggy, state["party_id"], NODE)
        address_id = address_of(state)
        guests = state["guests"]

        catalogs: list[RestaurantCatalog] = []
        for restaurant in state["restaurants"]:
            items: dict[str, CatalogItem] = {}
            try:
                for page in range(1, MAX_MENU_PAGES + 1):
                    menu = await swiggy.get_restaurant_menu(restaurant.id, address_id, page=page)
                    if menu.restaurant.is_open is False:
                        items = {}
                        break  # closed since the search
                    for item in menu.items:
                        items[item.id] = CatalogItem.from_swiggy(item)
                    if not menu.has_more:
                        break
            except SwiggyToolError:
                continue
            if not items:
                continue
            try:
                coupons = [
                    CouponInfo.from_swiggy(c)
                    for c in await swiggy.fetch_food_coupons(restaurant.id, address_id)
                ]
            except SwiggyToolError:
                coupons = []
            catalogs.append(RestaurantCatalog(restaurant=restaurant, items=items, coupons=coupons))

        ranked = rank_catalogs(catalogs, guests)
        coverable = set().union(*(covered_guests(c, guests) for c in ranked)) if ranked else set()
        left_out = [g for g in guests if g.id not in coverable]
        if left_out:
            names = ", ".join(g.name for g in left_out)
            log_node(state, NODE, AgentStatus.NO_RESTAURANTS)
            return {
                "catalogs": {c.restaurant.id: c for c in ranked},
                "status": AgentStatus.NO_RESTAURANTS,
                "message": f"No open restaurant nearby has a main dish that {names} can eat.",
            }
        log_node(state, NODE, "ok")
        return {"catalogs": {c.restaurant.id: c for c in ranked}}

    return fetch_menus_and_coupons
