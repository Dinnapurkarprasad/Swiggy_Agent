"""Shared test data: guests, catalogs from the mock Swiggy menus, and a fake LLM planner."""

from app.models.enums import (
    Allergy,
    Cuisine,
    FoodType,
    HungerLevel,
    Restriction,
    SpiceLevel,
)
from app.planner.catalog import CatalogItem, RestaurantCatalog, RestaurantOption
from app.planner.guests import GuestProfile
from app.planner.schema import DraftItem, DraftRestaurant, PlanDraft, PlanDrafts, PlannerInput
from app.swiggy.mock import MockSwiggyClient
from app.swiggy.mock_data import RESTAURANTS
from app.swiggy.models import Restaurant

HOME = "addr_home"


def guest(gid: str, food_type: FoodType = FoodType.NON_VEG, **kwargs: object) -> GuestProfile:
    return GuestProfile(id=gid, name=f"Guest {gid}", food_type=food_type, **kwargs)  # type: ignore[arg-type]


def party_guests() -> list[GuestProfile]:
    """Four guests who between them hit every hard rule."""
    return [
        GuestProfile(
            id="g1",
            name="Asha",
            food_type=FoodType.NON_VEG,
            restrictions=[Restriction.HALAL_ONLY],
            allergies=[Allergy.NUTS],
            spice=SpiceLevel.MEDIUM,
            cuisines=[Cuisine.BIRYANI_MUGHLAI],
            fav_dish="Biryani",
        ),
        GuestProfile(
            id="g2",
            name="Bina",
            food_type=FoodType.JAIN,
            spice=SpiceLevel.MILD,
            cuisines=[Cuisine.STREET_FOOD_CHAAT, Cuisine.SOUTH_INDIAN],
            fav_dish="Pav bhaji",
        ),
        GuestProfile(
            id="g3",
            name="Chetan",
            food_type=FoodType.PURE_VEG,
            allergies=[Allergy.DAIRY],
            cuisines=[Cuisine.SOUTH_INDIAN],
            fav_dish="Dosa",
        ),
        GuestProfile(
            id="g4",
            name="Dev",
            food_type=FoodType.NON_VEG,
            restrictions=[Restriction.NO_PORK],
            plus_ones=1,
            hunger=HungerLevel.VERY_HUNGRY,
            cuisines=[Cuisine.CHINESE],
            fav_dish="Momos",
        ),
    ]


async def mock_catalogs(swiggy: MockSwiggyClient, *ids: str) -> dict[str, RestaurantCatalog]:
    """Catalogs built from the mock's menus, the same way the agent builds them."""
    cards = {
        r["id"]: Restaurant.model_validate(
            {k: v for k, v in r.items() if k != "categories" and not k.startswith("mock")}
        )
        for r in RESTAURANTS
    }
    catalogs = {}
    for rid in ids or tuple(cards):
        menu = await swiggy.get_restaurant_menu(rid, HOME)
        catalogs[rid] = RestaurantCatalog(
            restaurant=RestaurantOption.from_swiggy(cards[rid]),
            items={i.id: CatalogItem.from_swiggy(i) for i in menu.items},
        )
    return catalogs


def draft(label: str, *restaurants: tuple[str, list[tuple[str, list[str]]]]) -> PlanDraft:
    return PlanDraft(
        label=label,
        restaurants=[
            DraftRestaurant(
                restaurant_id=rid,
                items=[DraftItem(menu_item_id=i, for_guests=g) for i, g in items],
            )
            for rid, items in restaurants
        ],
    )


def variety_plan() -> PlanDraft:
    """2 orders: Mumbai Chaat House + Momo Station."""
    return draft(
        "Max variety",
        ("r_chaat", [("mc_jain_pav_bhaji", ["g2"])]),
        ("r_momo", [("ms_chicken_momo", ["g1", "g4"]), ("ms_veg_momo", ["g3"])]),
    )


def balanced_plan() -> PlanDraft:
    """3 orders: biryani for 3.4 portions (4 x ₹300) must split in two, plus Dosa Corner."""
    return draft(
        "Balanced",
        ("r_biryani", [("bp_chicken_biryani", ["g1", "g4"])]),
        ("r_dosa", [("dc_plain_dosa", ["g2", "g3"])]),
    )


class FakePlanner:
    """Stands in for the LLM. Returns scripted answers in order and records every input."""

    def __init__(self, *answers: PlanDrafts | Exception) -> None:
        self.answers = list(answers)
        self.inputs: list[PlannerInput] = []

    async def __call__(self, planner_input: PlannerInput) -> PlanDrafts:
        self.inputs.append(planner_input)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer
