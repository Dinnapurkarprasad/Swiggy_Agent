"""GuestProfile: one guest's food needs, in the shape the agent works with.

The agent never touches database rows. The API layer turns each GuestResponse into a
GuestProfile with a short id ("g1", "g2", ...). Only those ids reach the LLM and the logs;
guest names stay in the plan the host sees.
"""

from collections.abc import Sequence

from pydantic import BaseModel, Field

from app.models import GuestResponse
from app.models.enums import (
    Allergy,
    Beverage,
    Cuisine,
    FoodType,
    HungerLevel,
    Restriction,
    SpiceLevel,
)

# How much one person eats compared with a "regular" eater (PRD §7: +20% / -20%).
HUNGER_FACTOR: dict[HungerLevel, float] = {
    HungerLevel.LIGHT: 0.8,
    HungerLevel.REGULAR: 1.0,
    HungerLevel.VERY_HUNGRY: 1.2,
}


class GuestProfile(BaseModel):
    id: str  # "g1", "g2", ... (stable within one party run)
    name: str  # shown to the host only; never sent to the LLM or logged
    plus_ones: int = Field(default=0, ge=0, le=3)
    kids: bool = False
    food_type: FoodType
    restrictions: list[Restriction] = []
    allergies: list[Allergy] = []
    other_allergy: str | None = None
    spice: SpiceLevel = SpiceLevel.ANY
    cuisines: list[Cuisine] = []
    fav_dish: str | None = None
    beverage: Beverage | None = None
    hunger: HungerLevel | None = None
    dessert: bool | None = None

    @property
    def headcount(self) -> int:
        """The guest plus the people they bring (plus-ones eat what the guest eats)."""
        return 1 + self.plus_ones

    @property
    def appetite(self) -> float:
        """Headcount scaled by hunger: 2 very hungry people = 2.4 portions."""
        return self.headcount * HUNGER_FACTOR[self.hunger or HungerLevel.REGULAR]

    @property
    def wants_beverage(self) -> bool:
        return self.beverage is not None and self.beverage != Beverage.NONE


def profiles_from_responses(responses: Sequence[GuestResponse]) -> list[GuestProfile]:
    """Number guests g1, g2, ... in the order they answered."""
    return [
        GuestProfile(
            id=f"g{index}",
            name=r.name,
            plus_ones=r.plus_ones,
            kids=r.kids,
            food_type=FoodType(r.food_type),
            restrictions=[Restriction(x) for x in r.restrictions],
            allergies=[Allergy(x) for x in r.allergies],
            other_allergy=r.other_allergy,
            spice=SpiceLevel(r.spice),
            cuisines=[Cuisine(x) for x in r.cuisines],
            fav_dish=r.fav_dish,
            beverage=Beverage(r.beverage) if r.beverage else None,
            hunger=HungerLevel(r.hunger) if r.hunger else None,
            dessert=r.dessert,
        )
        for index, r in enumerate(responses, start=1)
    ]
