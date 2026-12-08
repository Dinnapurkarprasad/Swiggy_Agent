"""The whole graph end to end on MockSwiggyClient, with a fake LLM (CLAUDE.md §9.4).

No API key and no real Swiggy: the planner is scripted, everything else is the real code.
"""

from typing import Any

from langgraph.types import Command

from app.agent.checkpoint import memory_checkpointer
from app.agent.deps import AgentDeps
from app.agent.graph import build_graph, initial_state, run_config
from app.agent.state import AgentStatus
from app.ordering.schema import OrderOutcome
from app.planner.schema import Plan, PlanDrafts
from app.swiggy.mock import MockSwiggyClient
from tests.factories import (
    HOME,
    FakePlanner,
    balanced_plan,
    draft,
    party_guests,
    variety_plan,
)

PARTY = "party-1"
GOOD = PlanDrafts(plans=[balanced_plan(), variety_plan()])
UNSAFE = PlanDrafts(
    plans=[draft("Unsafe", ("r_biryani", [("bp_chicken_biryani", ["g1", "g2", "g3", "g4"])]))]
)


class Harness:
    def __init__(self, *answers: PlanDrafts | Exception, address: str | None = HOME) -> None:
        self.swiggy = MockSwiggyClient(seed=7, coupon_failure_rate=0)
        self.planner = FakePlanner(*answers)
        self.sleeps: list[float] = []
        self.address = address

        async def no_sleep(seconds: float) -> None:
            self.sleeps.append(seconds)

        deps = AgentDeps(swiggy=self.swiggy, planner=self.planner, sleep=no_sleep)
        self.graph = build_graph(deps, checkpointer=memory_checkpointer())
        self.config = run_config(PARTY)

    async def start(self) -> dict[str, Any]:
        state = initial_state(PARTY, party_guests(), address_id=self.address)
        return await self.graph.ainvoke(state, self.config)

    async def answer(self, decision: dict[str, Any]) -> dict[str, Any]:
        return await self.graph.ainvoke(Command(resume=decision), self.config)

    async def paused_at(self) -> tuple[str, ...]:
        return (await self.graph.aget_state(self.config)).next


async def test_runs_to_approval_with_plans_sorted_in_code() -> None:
    h = Harness(GOOD)
    out = await h.start()
    assert await h.paused_at() == ("host_approval",)
    assert out["status"] is AgentStatus.AWAITING_APPROVAL
    plans: list[Plan] = out["plans"]
    # The LLM listed Balanced first; code sorts fewer orders first.
    assert [p.label for p in plans] == ["Max variety", "Balanced"]
    assert [p.order_count for p in plans] == [2, 3]
    assert all(o.to_pay_paise <= 1000_00 for p in plans for o in p.orders)
    assert out["__interrupt__"][0].value["plans"][0]["label"] == "Max variety"
    assert h.swiggy.placed_orders == []  # nothing is ordered before approval


async def test_llm_gets_trimmed_input_without_guest_names() -> None:
    h = Harness(GOOD)
    await h.start()
    sent = h.planner.inputs[0].model_dump_json()
    for name in ("Asha", "Bina", "Chetan", "Dev"):
        assert name not in sent
    restaurants = h.planner.inputs[0].restaurants
    assert all(len(r.menu) <= 20 for r in restaurants)
    assert "r_pizza" not in {r.id for r in restaurants}  # closed restaurants never reach it


async def test_invalid_plan_is_retried_with_the_errors() -> None:
    h = Harness(UNSAFE, GOOD)
    out = await h.start()
    assert out["status"] is AgentStatus.AWAITING_APPROVAL
    assert len(h.planner.inputs) == 2
    retry_errors = h.planner.inputs[1].previous_errors
    assert "Unsafe: g2 can't have it: Chicken dum biryani is non-veg" in retry_errors
    assert "Unsafe: g3 has no main dish they can eat" in retry_errors


async def test_gives_up_after_two_retries() -> None:
    h = Harness(UNSAFE)
    out = await h.start()
    assert len(h.planner.inputs) == 3
    assert out["status"] is AgentStatus.NO_VALID_PLAN
    assert await h.paused_at() == ()


async def test_planner_crash_counts_as_a_failed_attempt() -> None:
    h = Harness(ValueError("bad json"), GOOD)
    out = await h.start()
    assert out["status"] is AgentStatus.AWAITING_APPROVAL
    assert len(h.planner.inputs) == 2


async def test_regenerate_sends_the_hosts_feedback() -> None:
    h = Harness(GOOD)
    await h.start()
    out = await h.answer({"action": "regenerate", "feedback": "less biryani please"})
    assert out["status"] is AgentStatus.AWAITING_APPROVAL
    assert h.planner.inputs[-1].host_feedback == "less biryani please"
    assert await h.paused_at() == ("host_approval",)


async def test_unclear_answer_asks_again() -> None:
    h = Harness(GOOD)
    await h.start()
    await h.answer({"action": "approve", "plan_index": 9})
    assert await h.paused_at() == ("host_approval",)
    assert h.swiggy.placed_orders == []


async def test_cancel_ends_without_ordering() -> None:
    h = Harness(GOOD)
    await h.start()
    out = await h.answer({"action": "cancel"})
    assert out["status"] is AgentStatus.CANCELLED
    assert h.swiggy.placed_orders == []


async def test_approve_places_orders_and_tracks_to_delivery() -> None:
    h = Harness(GOOD)
    first = await h.start()
    out = await h.answer({"action": "approve", "plan_index": 1})  # Balanced: 3 orders
    assert out["status"] is AgentStatus.DELIVERED
    assert [r.outcome for r in out["orders"]] == [OrderOutcome.PLACED] * 3
    assert len(h.swiggy.placed_orders) == 3
    placed_ids = {o["orderId"] for o in h.swiggy.placed_orders}
    assert {r.swiggy_order_id for r in out["orders"]} == placed_ids
    assert all(t.status == "DELIVERED" for t in out["tracking"].values())
    assert set(h.sleeps) == {10.0}  # polls no faster than every 10 s
    assert sum(r.to_pay_paise or 0 for r in out["orders"]) == first["plans"][1].total_paise


async def test_partial_failure_stops_and_tells_the_host() -> None:
    h = Harness(GOOD)
    await h.start()
    h.swiggy.set_restaurant_open("r_momo", False)  # closes after the plan was approved
    out = await h.answer({"action": "approve", "plan_index": 0})  # Max variety: chaat, momo
    outcomes = [r.outcome for r in out["orders"]]
    assert outcomes == [OrderOutcome.PLACED, OrderOutcome.FAILED]
    assert out["status"] is AgentStatus.PARTIAL_FAILURE
    assert len(h.swiggy.placed_orders) == 1  # no silent re-plan or re-order
    message = out["message"]
    assert "Momo Station" in message
    assert "Still without food: Asha, Chetan, Dev." in message
    assert "could feed them" in message
    assert all(t.status == "DELIVERED" for t in out["tracking"].values())  # the placed one


async def test_no_guests_ends_early() -> None:
    h = Harness(GOOD)
    out = await h.graph.ainvoke(initial_state(PARTY, [], address_id=HOME), h.config)
    assert out["status"] is AgentStatus.NO_GUESTS
    assert h.planner.inputs == []


async def test_asks_for_an_address_when_swiggy_has_several() -> None:
    h = Harness(GOOD, address=None)
    out = await h.start()
    assert out["status"] is AgentStatus.NEEDS_ADDRESS
    assert h.planner.inputs == []


async def test_state_survives_the_checkpoint_as_real_models() -> None:
    h = Harness(GOOD)
    await h.start()
    snapshot = await h.graph.aget_state(h.config)
    assert isinstance(snapshot.values["plans"][0], Plan)
    assert snapshot.values["status"] is AgentStatus.AWAITING_APPROVAL
