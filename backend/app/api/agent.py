"""Host endpoints that drive the party agent (PRD §13).

    GET  /host/swiggy/addresses                     delivery addresses to pick from
    POST /host/parties/{id}/plans/generate          start the agent (runs in the background)
    GET  /host/parties/{id}/plans                   progress, plans, orders, tracking (poll)
    POST /host/parties/{id}/plans/{index}/approve   approve a plan: orders are placed
    POST /host/parties/{id}/plans/regenerate        new plans, with the host's feedback
    POST /host/parties/{id}/plans/cancel            stop without ordering

Every route needs sign-in and only works on the host's own party. The LLM never places
orders: approving resumes the graph at host_approval, and the place_orders node (code)
does the ordering, each order ≤ ₹1000 checked again against the live cart.
"""

import uuid
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import col, select

from app.agent.checkpoint import memory_checkpointer
from app.agent.deps import AgentDeps
from app.agent.llm import get_plan_generator
from app.agent.runner import (
    AgentRun,
    AgentRunner,
    RunBusyError,
    RunNotFoundError,
    RunNotWaitingError,
)
from app.agent.state import AgentStatus, HostDecision
from app.api.common import get_host_party_or_404
from app.auth import CurrentUser
from app.config import get_settings
from app.db import SessionDep, get_sessionmaker
from app.log import get_logger
from app.models import GuestResponse, Party
from app.models.enums import PartyStatus, SwiggyMode
from app.ordering.track import MIN_POLL_INTERVAL_S
from app.planner.guests import profiles_from_responses
from app.schemas.agent import (
    AddressBookOut,
    AddressOut,
    AgentRunOut,
    GenerateRequest,
    GuestRef,
    RegenerateRequest,
)
from app.swiggy.factory import get_swiggy_client

router = APIRouter(prefix="/host", tags=["agent"])
log = get_logger(__name__)

# The mock moves an order one step per poll, so a short interval keeps the demo snappy.
# Real Swiggy asks for ≥10 s between track_* calls (/docs/operate/rate-limits).
MOCK_POLL_INTERVAL_S = 3.0

# Agent status → party status shown in the party list. Statuses that end a run without
# orders put the party back to "collecting", so guests can still answer and the host can
# run the agent again.
_PARTY_STATUS: dict[AgentStatus, PartyStatus] = {
    AgentStatus.PLANNING: PartyStatus.PLANNING,
    AgentStatus.AWAITING_APPROVAL: PartyStatus.AWAITING_APPROVAL,
    AgentStatus.ORDERING: PartyStatus.ORDERING,
    AgentStatus.ORDERED: PartyStatus.DONE,
    AgentStatus.DELIVERED: PartyStatus.DONE,
    AgentStatus.TRACKING_STOPPED: PartyStatus.DONE,
    AgentStatus.PARTIAL_FAILURE: PartyStatus.DONE,
    AgentStatus.NO_GUESTS: PartyStatus.COLLECTING,
    AgentStatus.NEEDS_ADDRESS: PartyStatus.COLLECTING,
    AgentStatus.NO_RESTAURANTS: PartyStatus.COLLECTING,
    AgentStatus.NO_VALID_PLAN: PartyStatus.COLLECTING,
    AgentStatus.ORDER_FAILED: PartyStatus.COLLECTING,
    AgentStatus.CANCELLED: PartyStatus.COLLECTING,
}


def make_agent_deps() -> AgentDeps:
    settings = get_settings()
    mock = settings.swiggy_mode is SwiggyMode.MOCK
    return AgentDeps(
        # One client per run: the mock keeps its cart and orders in memory, so parties
        # running at the same time don't share a cart.
        swiggy=get_swiggy_client(),
        planner=get_plan_generator(settings),
        poll_interval_s=MOCK_POLL_INTERVAL_S if mock else MIN_POLL_INTERVAL_S,
    )


async def sync_party_status(party_id: str, agent_status: AgentStatus | None, failed: bool) -> None:
    """Mirror the run's status onto the party row (its own DB session: runs outlive requests)."""
    target = PartyStatus.COLLECTING if failed else _PARTY_STATUS.get(agent_status)  # type: ignore[arg-type]
    if target is None:
        return
    async with get_sessionmaker()() as session:
        party = await session.get(Party, uuid.UUID(party_id))
        if party is None or party.status == target:
            return
        if failed and party.status in (PartyStatus.ORDERING, PartyStatus.DONE):
            return  # orders may exist: don't reopen the party
        party.status = target
        await session.commit()
    log.info("party status", extra={"party_id": party_id, "status": target})


@lru_cache
def get_agent_runner() -> AgentRunner:
    return AgentRunner(make_agent_deps, memory_checkpointer(), on_status=sync_party_status)


RunnerDep = Annotated[AgentRunner, Depends(get_agent_runner)]


async def run_out(run: AgentRun) -> AgentRunOut:
    values = await run.values()
    guests = values.get("guests", [])
    return AgentRunOut(
        run_id=run.run_id,
        status=values.get("status"),
        running=run.running,
        awaiting_decision=await run.awaiting_decision(),
        current_node=run.current_node,
        completed_nodes=run.completed_nodes,
        attempts=values.get("attempts", 0),
        message=values.get("message"),
        error=run.error,
        host_feedback=values.get("host_feedback"),
        summary=values.get("summary"),
        guests=[GuestRef(id=g.id, name=g.name, headcount=g.headcount) for g in guests],
        plans=values.get("plans", []),
        approved_plan=values.get("approved_plan"),
        orders=values.get("orders", []),
        tracking=list(values.get("tracking", {}).values()),
        started_at=run.started_at,
        updated_at=run.updated_at,
    )


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail=detail)


@router.get("/swiggy/addresses")
async def list_addresses(_: CurrentUser) -> AddressBookOut:
    """The host's Swiggy saved addresses (the mock's two addresses in mock mode)."""
    book = await get_swiggy_client().get_addresses()
    return AddressBookOut(
        addresses=[
            AddressOut(
                id=a.id, label=a.address_category or a.address_tag or "Saved", line=a.address_line
            )
            for a in book.addresses
        ],
        default_address_id=book.resolution.default_address_id,
    )


@router.post("/parties/{party_id}/plans/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_plans(
    party_id: uuid.UUID,
    body: GenerateRequest,
    host: CurrentUser,
    session: SessionDep,
    runner: RunnerDep,
) -> AgentRunOut:
    party = await get_host_party_or_404(session, party_id, host.id)
    if party.status == PartyStatus.DONE:
        raise _conflict("Orders were already placed for this party")
    responses = (
        await session.exec(
            select(GuestResponse)
            .where(GuestResponse.party_id == party.id)
            .order_by(col(GuestResponse.created_at))
        )
    ).all()
    if not responses:
        raise _conflict("No guest has filled the form yet. Share the link first.")

    # Mark the party first: a fast run (e.g. "no restaurants") may update it again at once.
    previous_status = party.status
    party.status = PartyStatus.PLANNING
    if body.address_id:
        party.address_id = body.address_id
    await session.commit()
    try:
        run = await runner.start(
            str(party.id),
            {
                "party_id": str(party.id),
                "guests": profiles_from_responses(responses),
                "address_id": body.address_id,
                "budget_per_person_paise": party.budget_per_person_paise,
            },
        )
    except RunBusyError as exc:
        raise _conflict("The agent is already working on this party") from exc
    except (RuntimeError, NotImplementedError) as exc:  # LLM key missing, unsupported mode
        party.status = previous_status
        await session.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    log.info("agent started", extra={"party_id": str(party.id)})
    return await run_out(run)


@router.get("/parties/{party_id}/plans")
async def get_plans(
    party_id: uuid.UUID, host: CurrentUser, session: SessionDep, runner: RunnerDep
) -> AgentRunOut | None:
    """The latest run, or null if the agent hasn't run since the server started."""
    party = await get_host_party_or_404(session, party_id, host.id)
    run = runner.get(str(party.id))
    return await run_out(run) if run else None


async def _decide(party: Party, runner: AgentRunner, decision: HostDecision) -> AgentRunOut:
    try:
        run = await runner.decide(str(party.id), decision)
    except RunNotFoundError as exc:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="No plans for this party. Generate them first."
        ) from exc
    except RunNotWaitingError as exc:
        raise _conflict("The plans aren't waiting for your decision right now") from exc
    log.info("host decision", extra={"party_id": str(party.id), "status": decision.action})
    return await run_out(run)


@router.post("/parties/{party_id}/plans/{plan_index}/approve", status_code=status.HTTP_202_ACCEPTED)
async def approve_plan(
    party_id: uuid.UUID, plan_index: int, host: CurrentUser, session: SessionDep, runner: RunnerDep
) -> AgentRunOut:
    party = await get_host_party_or_404(session, party_id, host.id)
    run = runner.get(str(party.id))
    if run is not None:
        plans = (await run.values()).get("plans", [])
        if not 0 <= plan_index < len(plans):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="That plan doesn't exist")
    return await _decide(party, runner, HostDecision(action="approve", plan_index=plan_index))


@router.post("/parties/{party_id}/plans/regenerate", status_code=status.HTTP_202_ACCEPTED)
async def regenerate_plans(
    party_id: uuid.UUID,
    body: RegenerateRequest,
    host: CurrentUser,
    session: SessionDep,
    runner: RunnerDep,
) -> AgentRunOut:
    party = await get_host_party_or_404(session, party_id, host.id)
    feedback = (body.feedback or "").strip() or None
    return await _decide(party, runner, HostDecision(action="regenerate", feedback=feedback))


@router.post("/parties/{party_id}/plans/cancel")
async def cancel_plans(
    party_id: uuid.UUID, host: CurrentUser, session: SessionDep, runner: RunnerDep
) -> AgentRunOut:
    party = await get_host_party_or_404(session, party_id, host.id)
    return await _decide(party, runner, HostDecision(action="cancel"))
