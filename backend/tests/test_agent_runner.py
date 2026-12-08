"""The background runner the API uses: start, pause for the host, approve, regenerate, cancel.

Runs the real graph on MockSwiggyClient with the offline planner (no LLM, no key) and a
no-op sleep, so tracking finishes instantly.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.agent.checkpoint import memory_checkpointer
from app.agent.deps import AgentDeps
from app.agent.offline_planner import OfflinePlanGenerator
from app.agent.runner import (
    ERROR_MESSAGE,
    AgentRunner,
    RunBusyError,
    RunNotFoundError,
    RunNotWaitingError,
)
from app.agent.state import AgentStatus, HostDecision
from app.main import app
from app.ordering.schema import OrderOutcome
from app.planner.catalog import guest_for_llm, restaurant_for_llm
from app.planner.schema import PlannerInput
from app.planner.validate import ORDER_CAP_PAISE, check_draft
from app.swiggy.mock import MockSwiggyClient
from tests.factories import HOME, mock_catalogs, party_guests

PARTY = "party-1"


async def _no_sleep(_: float) -> None:
    return None


class Recorder:
    def __init__(self) -> None:
        self.calls: list[tuple[str, AgentStatus | None, bool]] = []

    async def __call__(self, party_id: str, status: AgentStatus | None, failed: bool) -> None:
        self.calls.append((party_id, status, failed))


def make_runner(recorder: Recorder | None = None) -> AgentRunner:
    def deps() -> AgentDeps:
        return AgentDeps(
            swiggy=MockSwiggyClient(seed=7, coupon_failure_rate=0.0),
            planner=OfflinePlanGenerator(),
            sleep=_no_sleep,
        )

    return AgentRunner(deps, memory_checkpointer(), on_status=recorder)


def initial() -> dict:
    return {"party_id": PARTY, "guests": party_guests(), "address_id": HOME}


async def started(runner: AgentRunner):  # type: ignore[no-untyped-def]
    run = await runner.start(PARTY, initial())  # type: ignore[arg-type]
    assert run.task is not None
    await run.task
    return run


async def test_offline_planner_drafts_pass_the_hard_checks() -> None:
    swiggy = MockSwiggyClient(seed=1)
    guests = party_guests()
    catalogs = await mock_catalogs(swiggy)
    planner_input = PlannerInput(
        guests=[guest_for_llm(g) for g in guests],
        restaurants=[restaurant_for_llm(c, guests) for c in catalogs.values()],
    )
    drafts = await OfflinePlanGenerator()(planner_input)

    assert 1 <= len(drafts.plans) <= 3
    for draft in drafts.plans:
        assert check_draft(draft, catalogs, guests).ok


async def test_run_pauses_for_the_host_with_valid_plans() -> None:
    recorder = Recorder()
    runner = make_runner(recorder)
    run = await started(runner)

    values = await run.values()
    assert values["status"] is AgentStatus.AWAITING_APPROVAL
    assert await run.awaiting_decision()
    assert values["plans"]
    for plan in values["plans"]:
        assert all(o.to_pay_paise <= ORDER_CAP_PAISE for o in plan.orders)
    assert "generate_plans" in run.completed_nodes
    assert (PARTY, AgentStatus.AWAITING_APPROVAL, False) in recorder.calls


async def test_approve_places_orders_and_tracks_to_delivered() -> None:
    recorder = Recorder()
    runner = make_runner(recorder)
    run = await started(runner)

    await runner.decide(PARTY, HostDecision(action="approve", plan_index=0))
    assert run.task is not None
    await run.task

    values = await run.values()
    assert values["status"] is AgentStatus.DELIVERED
    assert all(o.outcome is OrderOutcome.PLACED for o in values["orders"])
    assert len(values["orders"]) == len(values["approved_plan"].orders)
    assert all(t.status == "DELIVERED" for t in values["tracking"].values())
    assert (PARTY, AgentStatus.DELIVERED, False) in recorder.calls


async def test_regenerate_with_feedback_pauses_again() -> None:
    runner = make_runner()
    run = await started(runner)

    await runner.decide(PARTY, HostDecision(action="regenerate", feedback="cheaper please"))
    assert run.task is not None
    await run.task

    values = await run.values()
    assert values["status"] is AgentStatus.AWAITING_APPROVAL
    assert values["host_feedback"] == "cheaper please"
    assert await run.awaiting_decision()


async def test_cancel_ends_the_run_and_a_new_run_can_start() -> None:
    runner = make_runner()
    run = await started(runner)

    await runner.decide(PARTY, HostDecision(action="cancel"))
    assert run.task is not None
    await run.task
    assert (await run.values())["status"] is AgentStatus.CANCELLED
    assert not await run.awaiting_decision()

    again = await started(runner)
    assert again.run_id != run.run_id
    # A fresh thread: nothing from the cancelled run leaks in.
    assert (await again.values()).get("orders") is None


async def test_cannot_start_twice_or_decide_out_of_turn() -> None:
    runner = make_runner()
    with pytest.raises(RunNotFoundError):
        await runner.decide(PARTY, HostDecision(action="cancel"))

    run = await started(runner)
    with pytest.raises(RunBusyError):
        await runner.start(PARTY, initial())  # type: ignore[arg-type]

    await runner.decide(PARTY, HostDecision(action="cancel"))
    assert run.task is not None
    await run.task
    with pytest.raises(RunNotWaitingError):
        await runner.decide(PARTY, HostDecision(action="approve", plan_index=0))


class BrokenSwiggy(MockSwiggyClient):
    async def search_restaurants(self, query: str, address_id: str, offset: int = 0):  # type: ignore[no-untyped-def]
        raise ValueError("boom")


async def test_a_crash_is_reported_not_swallowed() -> None:
    recorder = Recorder()

    def deps() -> AgentDeps:
        return AgentDeps(swiggy=BrokenSwiggy(), planner=OfflinePlanGenerator(), sleep=_no_sleep)

    runner = AgentRunner(deps, memory_checkpointer(), on_status=recorder)
    run = await started(runner)

    assert run.error == ERROR_MESSAGE
    assert not run.running
    assert recorder.calls[-1][2] is True  # listener told the run failed


def test_agent_routes_require_login() -> None:
    client = TestClient(app)
    pid = uuid.uuid4()
    assert client.get("/host/swiggy/addresses").status_code == 401
    assert client.get(f"/host/parties/{pid}/plans").status_code == 401
    assert client.post(f"/host/parties/{pid}/plans/generate", json={}).status_code == 401
    assert client.post(f"/host/parties/{pid}/plans/0/approve").status_code == 401
    assert client.post(f"/host/parties/{pid}/plans/regenerate", json={}).status_code == 401
    assert client.post(f"/host/parties/{pid}/plans/cancel").status_code == 401


def test_demo_login_is_off_by_default() -> None:
    client = TestClient(app)
    assert client.get("/auth/config").json()["dev_login"] is False
    assert client.post("/auth/dev", json={}).status_code == 404
