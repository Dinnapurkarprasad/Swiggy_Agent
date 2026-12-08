"""What the nodes need from outside: the Swiggy client, the LLM planner, and timing.

Passed in when the graph is built (not stored in the state), so tests can hand in the mock
Swiggy client, a fake planner and a no-op sleep, and production can hand in the real ones.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.agent.llm import PlanGenerator
from app.ordering.track import MIN_POLL_INTERVAL_S
from app.swiggy.client import SwiggyClient


@dataclass
class AgentDeps:
    swiggy: SwiggyClient
    planner: PlanGenerator
    poll_interval_s: float = MIN_POLL_INTERVAL_S  # keep ≥10 s against real Swiggy
    max_tracking_rounds: int = 360  # 360 x 10 s = 1 hour
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep
