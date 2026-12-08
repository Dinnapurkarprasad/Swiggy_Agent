"""Quantities come from fixed rules in code (PRD §7), never from the LLM."""

from app.models.enums import HungerLevel
from app.planner.dish import analyze_dish
from app.planner.quantities import DishLine, plan_quantities
from tests.factories import guest

GRAVY = analyze_dish("Dal tadka", None, True, "Curries")
NAAN = analyze_dish("Butter naan", None, True, "Breads")
RICE = analyze_dish("Jeera rice", None, True, "Rice")
BIRYANI = analyze_dish("Chicken biryani", "Serves 1", False, "Biryani")
BIG_BIRYANI = analyze_dish("Chicken biryani handi", "Serves 3", False, "Biryani")
DESSERT = analyze_dish("Gulab jamun", None, True, "Desserts")


def guests(n: int, **kwargs: object) -> list:  # type: ignore[type-arg]
    return [guest(f"g{i}", **kwargs) for i in range(1, n + 1)]


def qty(facts, people) -> int:  # type: ignore[no-untyped-def]
    line = DishLine("x", facts, [g.id for g in people])
    return plan_quantities([line], people)["x"]


def test_one_gravy_per_three_people() -> None:
    assert qty(GRAVY, guests(3)) == 1
    assert qty(GRAVY, guests(4)) == 2
    assert qty(GRAVY, guests(6)) == 2


def test_breads_two_and_a_half_per_person() -> None:
    assert qty(NAAN, guests(2)) == 5
    assert qty(NAAN, guests(3)) == 8  # 7.5 rounds up


def test_rice_one_per_three_and_a_half() -> None:
    assert qty(RICE, guests(7)) == 2
    assert qty(RICE, guests(8)) == 3


def test_hunger_scales_up_and_down() -> None:
    assert qty(GRAVY, guests(3, hunger=HungerLevel.VERY_HUNGRY)) == 2  # 3.6 / 3
    assert qty(GRAVY, guests(4, hunger=HungerLevel.LIGHT)) == 2  # 3.2 / 3
    assert qty(GRAVY, guests(3, hunger=HungerLevel.LIGHT)) == 1  # 2.4 / 3


def test_rounding_ignores_float_noise() -> None:
    # 5 light eaters x 2.5 breads = 0.8 * 5 * 2.5 = 10.000000000000002 in floats
    assert qty(NAAN, guests(5, hunger=HungerLevel.LIGHT)) == 10


def test_plus_ones_eat_like_their_guest() -> None:
    assert qty(BIRYANI, [guest("g1", plus_ones=2)]) == 3


def test_single_serve_mains_use_serves() -> None:
    assert qty(BIRYANI, guests(4)) == 4
    assert qty(BIG_BIRYANI, guests(4)) == 2


def test_appetite_is_shared_between_two_mains() -> None:
    people = guests(4)
    ids = [g.id for g in people]
    lines = [DishLine("biryani", BIRYANI, ids), DishLine("dal", GRAVY, ids)]
    result = plan_quantities(lines, people)
    assert result == {"biryani": 2, "dal": 1}  # 4 x 0.5 = 2 biryanis; 2 / 3 → 1 dal


def test_dessert_is_per_person_whatever_the_hunger() -> None:
    assert qty(DESSERT, guests(3, hunger=HungerLevel.VERY_HUNGRY)) == 3


def test_at_least_one_unit() -> None:
    assert qty(GRAVY, guests(1, hunger=HungerLevel.LIGHT)) == 1
