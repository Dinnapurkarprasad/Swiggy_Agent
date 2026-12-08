"""How many of each dish to order: fixed rules in code, never an LLM guess (PRD §7).

Rules (tune here, tests in tests/test_quantities.py):
- 1 gravy (curry/dal) per 3 people, 1 rice per 3-4 people (3.5), 2.5 breads per person,
  1 side per 4 people, 1 dessert / drink per person, single-serve mains by their "Serves N".
- Hunger: Light x0.8, Regular x1.0, Very hungry x1.2. Plus-ones eat like their guest.
- When a guest gets several dishes of the same kind (two mains), their appetite is shared
  between them, so nobody is counted twice.
- Round up to whole units, minimum 1.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from app.planner.dish import MAIN_COURSES, Course, DishFacts, units_needed
from app.planner.guests import GuestProfile


@dataclass(frozen=True)
class DishLine:
    key: str  # anything unique per line, e.g. "r_dosa/dc_plain_dosa"
    facts: DishFacts
    for_guests: Sequence[str]


def _group(course: Course) -> str:
    # Mains and gravies share one appetite: a guest with dal + biryani eats half of each.
    return "main" if course in MAIN_COURSES else course.value


def plan_quantities(lines: Sequence[DishLine], guests: Sequence[GuestProfile]) -> dict[str, int]:
    by_id = {g.id: g for g in guests}

    # How many dishes of each group every guest shares their appetite between.
    dishes_per_guest: dict[tuple[str, str], int] = defaultdict(int)
    for line in lines:
        for gid in set(line.for_guests):
            dishes_per_guest[(gid, _group(line.facts.course))] += 1

    result: dict[str, int] = {}
    for line in lines:
        group = _group(line.facts.course)
        portions = 0.0
        for gid in set(line.for_guests):
            guest = by_id.get(gid)
            if guest is None:
                continue  # unknown ids are reported by validate_plans
            per_person = guest.headcount if group in ("dessert", "beverage") else guest.appetite
            portions += per_person / dishes_per_guest[(gid, group)]
        result[line.key] = units_needed(portions, line.facts)
    return result
