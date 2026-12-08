"""Runs the party agent in the background and remembers each party's latest run.

The graph can take a while (several Swiggy calls and an LLM call), and then pauses at
host_approval for as long as the host needs. So the API never runs it inside a request:

    POST /plans/generate   → runner.start()   → an asyncio task drives the graph
    GET  /plans            → runner.get()      → the dashboard polls the saved state
    POST /plans/0/approve  → runner.decide()   → a new task resumes from the checkpoint

Each run has its own checkpoint thread (`{party_id}:{random}`), so starting again after a
cancel or a failure never mixes in old plans or orders. The graph streams in "tasks" mode,
which reports when each node starts and finishes; that is what the progress view shows.

Why not Redis or a job queue? One local process can run a handful of parties at once, and
asyncio tasks cost nothing to set up. The state lives in the checkpointer, not in the task,
so moving the work to a worker (arq/Celery on Redis) later means changing where _drive()
runs, not the graph. Today the checkpointer is in memory, so a server restart forgets
the runs; the Postgres checkpointer (next step) fixes that.
"""

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, RunnableConfig

from app.agent.deps import AgentDeps
from app.agent.graph import RECURSION_LIMIT, build_graph
from app.agent.state import AgentState, AgentStatus, HostDecision
from app.log import get_logger
from app.models.base import utcnow

log = get_logger("app.agent.runner")

# Called whenever a run's status changes (the API mirrors it onto the party row).
StatusListener = Callable[[str, AgentStatus | None, bool], Awaitable[None]]

ERROR_MESSAGE = "The agent stopped unexpectedly. Check the server logs, then try again."


class RunBusyError(Exception):
    """A run for this party is still working or waiting for the host."""


class RunNotFoundError(Exception):
    """This party has no run (never started, or the server restarted)."""


class RunNotWaitingError(Exception):
    """The run isn't paused at host_approval, so there is nothing to decide."""


@dataclass
class AgentRun:
    run_id: str
    party_id: str
    graph: CompiledStateGraph[AgentState, None, AgentState, AgentState]
    started_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    current_node: str | None = None
    completed_nodes: list[str] = field(default_factory=list)  # in finishing order
    error: str | None = None
    task: asyncio.Task[None] | None = None

    @property
    def config(self) -> RunnableConfig:
        return {"configurable": {"thread_id": self.run_id}, "recursion_limit": RECURSION_LIMIT}

    @property
    def running(self) -> bool:
        return self.task is not None and not self.task.done()

    async def values(self) -> AgentState:
        snapshot = await self.graph.aget_state(self.config)
        return snapshot.values  # type: ignore[return-value]

    async def awaiting_decision(self) -> bool:
        if self.running:
            return False
        snapshot = await self.graph.aget_state(self.config)
        return bool(snapshot.interrupts)


class AgentRunner:
    def __init__(
        self,
        make_deps: Callable[[], AgentDeps],
        checkpointer: BaseCheckpointSaver[Any],
        on_status: StatusListener | None = None,
    ) -> None:
        self._make_deps = make_deps
        self._checkpointer = checkpointer
        self._on_status = on_status
        self._runs: dict[str, AgentRun] = {}
        self._lock = asyncio.Lock()

    def get(self, party_id: str) -> AgentRun | None:
        return self._runs.get(party_id)

    async def start(self, party_id: str, state: AgentState) -> AgentRun:
        async with self._lock:
            existing = self._runs.get(party_id)
            if existing and (existing.running or await existing.awaiting_decision()):
                raise RunBusyError
            # make_deps may raise (e.g. no LLM key): nothing is started then.
            graph = build_graph(self._make_deps(), checkpointer=self._checkpointer)
            run = AgentRun(
                run_id=f"{party_id}:{uuid.uuid4().hex[:10]}", party_id=party_id, graph=graph
            )
            self._runs[party_id] = run
            run.task = asyncio.create_task(self._drive(run, state))
        return run

    async def decide(self, party_id: str, decision: HostDecision) -> AgentRun:
        async with self._lock:
            run = self._runs.get(party_id)
            if run is None:
                raise RunNotFoundError
            if not await run.awaiting_decision():
                raise RunNotWaitingError
            run.error = None
            run.task = asyncio.create_task(
                self._drive(run, Command(resume=decision.model_dump(mode="json")))
            )
        return run

    async def shutdown(self) -> None:
        tasks = [r.task for r in self._runs.values() if r.task and not r.task.done()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _drive(self, run: AgentRun, graph_input: AgentState | Command[Any]) -> None:
        last_status = (await run.values()).get("status")
        try:
            async for event in run.graph.astream(graph_input, run.config, stream_mode="tasks"):
                name = event.get("name")
                run.updated_at = utcnow()
                if "result" not in event and "error" not in event:  # a node started
                    run.current_node = name
                    continue
                run.current_node = None
                if name:
                    run.completed_nodes.append(name)
                status = (await run.values()).get("status")
                if status != last_status:
                    last_status = status
                    await self._notify(run, status, failed=False)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("agent run failed", extra={"party_id": run.party_id})
            run.error = ERROR_MESSAGE
            await self._notify(run, last_status, failed=True)
        finally:
            run.current_node = None
            run.updated_at = utcnow()

    async def _notify(self, run: AgentRun, status: AgentStatus | None, *, failed: bool) -> None:
        if self._on_status is None:
            return
        try:
            await self._on_status(run.party_id, status, failed)
        except Exception:  # the run must not die because a status write failed
            log.exception("status listener failed", extra={"party_id": run.party_id})
