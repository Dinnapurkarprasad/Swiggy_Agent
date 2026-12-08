"""Structured logging around every Swiggy call (CLAUDE.md §8).

traced(client, party_id, node) wraps any SwiggyClient. Each tool call logs one line with
party_id, node, tool, duration_ms and status. Arguments and results are never logged, so
tokens and guest details can't leak into logs.
"""

import time
from collections.abc import Callable
from typing import Any, cast

from app.log import get_logger
from app.swiggy.client import SwiggyClient, SwiggyToolError

log = get_logger("app.swiggy")

TOOL_NAMES = frozenset(n for n in vars(SwiggyClient) if not n.startswith("_"))


class _TracedSwiggy:
    def __init__(self, inner: SwiggyClient, party_id: str, node: str) -> None:
        self._inner = inner
        self._party_id = party_id
        self._node = node

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._inner, name)
        if name not in TOOL_NAMES:
            return attr
        return self._wrap(name, attr)

    def _wrap(self, tool: str, method: Callable[..., Any]) -> Callable[..., Any]:
        async def call(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            status = "ok"
            try:
                return await method(*args, **kwargs)
            except SwiggyToolError:
                status = "error"
                raise
            finally:
                log.info(
                    "swiggy call",
                    extra={
                        "party_id": self._party_id,
                        "node": self._node,
                        "tool": tool,
                        "duration_ms": round((time.perf_counter() - start) * 1000),
                        "status": status,
                    },
                )

        return call


def traced(client: SwiggyClient, party_id: str, node: str) -> SwiggyClient:
    return cast(SwiggyClient, _TracedSwiggy(client, party_id, node))
