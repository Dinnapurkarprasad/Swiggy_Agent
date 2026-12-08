"""Searching, shortlisting and trimming menus: all filtering and sorting happens in Python."""

from app.models.enums import Allergy, Cuisine, FoodType
from app.planner.catalog import (
    FALLBACK_QUERIES,
    MAX_QUERIES,
    guest_for_llm,
    menu_for_llm,
    rank_catalogs,
    search_queries,
    shortlist_restaurants,
)
from app.planner.dish import Course
from app.swiggy.mock import MockSwiggyClient
from tests.factories import HOME, guest, mock_catalogs, party_guests


def test_search_queries_most_wanted_cuisine_first_then_favourites_then_jain() -> None:
    assert search_queries(party_guests()) == [
        "south indian",  # two guests asked for it
        "biryani",
        "chaat",
        "chinese",
        "pav bhaji",  # favourites, lower-cased; "biryani" isn't repeated
        "dosa",
        "momos",
        "jain",
    ]


def test_search_queries_fall_back_and_stay_short() -> None:
    assert search_queries([guest("g1")]) == list(FALLBACK_QUERIES)
    many = [guest(f"g{i}", cuisines=[c]) for i, c in enumerate(Cuisine)]
    assert len(search_queries(many)) == MAX_QUERIES


async def test_shortlist_drops_closed_restaurants_and_duplicates() -> None:
    swiggy = MockSwiggyClient(seed=1)
    found = []
    for q in ("pizza", "biryani", "biryani", "south indian"):
        found += (await swiggy.search_restaurants(q, HOME)).restaurants
    ids = [r.id for r in shortlist_restaurants(found, party_guests())]
    assert "r_pizza" not in ids  # CLOSED in the mock
    assert len(ids) == len(set(ids))
    assert ids[0] == "r_dosa"  # matches the most guests' cuisines


async def test_rank_catalogs_drops_restaurants_that_feed_nobody() -> None:
    catalogs = await mock_catalogs(MockSwiggyClient(seed=1))
    # Momos, chaat and pizza are all wheat: nothing there for a veg guest who can't have gluten.
    veg_no_gluten = [guest("g1", FoodType.PURE_VEG, allergies=[Allergy.GLUTEN])]
    ranked = [c.restaurant.id for c in rank_catalogs(catalogs.values(), veg_no_gluten, 10)]
    assert ranked == ["r_dosa", "r_biryani", "r_punjabi"]


async def test_menu_for_llm_only_lists_safe_orderable_dishes_in_order() -> None:
    catalogs = await mock_catalogs(MockSwiggyClient(seed=1), "r_biryani", "r_dosa")
    guests = party_guests()
    menu = menu_for_llm(catalogs["r_biryani"], guests)
    ids = [m.id for m in menu]
    assert "bp_paneer_biryani" not in ids  # out of stock
    courses = [list(Course).index(m.course) for m in menu]
    assert courses == sorted(courses)  # mains first
    assert all(m.ok_for for m in menu)  # nobody-can-eat dishes are dropped

    dosa = {m.id: m.ok_for for m in menu_for_llm(catalogs["r_dosa"], guests)}
    assert "g2" not in dosa["dc_masala_dosa"]  # potato filling: not Jain
    assert "g3" not in dosa["dc_ghee_roast"]  # ghee: g3 is allergic to dairy


async def test_desserts_and_drinks_only_when_someone_wants_them() -> None:
    catalogs = await mock_catalogs(MockSwiggyClient(seed=1))
    nobody = [guest("g1", dessert=False)]
    menus = [m for c in catalogs.values() for m in menu_for_llm(c, nobody)]
    assert not any(m.course in (Course.DESSERT, Course.BEVERAGE) for m in menus)


def test_the_llm_never_sees_guest_names() -> None:
    brief = guest_for_llm(party_guests()[0])
    assert "Asha" not in brief.model_dump_json()
    assert brief.id == "g1"
