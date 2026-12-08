"""The LLM boundary (CLAUDE.md §3.1): the LLM picks dishes and nothing else."""

import re
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from pydantic import Field

from app.agent.llm import LangChainPlanGenerator, get_plan_generator
from app.agent.nodes.generate import build_planner_input
from app.config import Settings
from app.planner.schema import PlanDrafts
from app.swiggy.mock import MockSwiggyClient
from tests.factories import HOME, mock_catalogs, party_guests, variety_plan

APP = Path(__file__).resolve().parents[1] / "app"


def python_files_mentioning(pattern: str) -> set[str]:
    return {
        str(p.relative_to(APP))
        for p in APP.rglob("*.py")
        if re.search(pattern, p.read_text(encoding="utf-8"))
    }


def test_only_the_ordering_code_calls_place_food_order() -> None:
    callers = python_files_mentioning(r"\.place_food_order\(")
    assert callers == {"ordering/place.py"}


def test_no_tools_are_ever_bound_to_the_llm() -> None:
    assert python_files_mentioning(r"bind_tools|create_react_agent|ToolNode") == set()


def test_missing_api_key_fails_loudly() -> None:
    with pytest.raises(RuntimeError, match="GOOGLE_API_KEY"):
        get_plan_generator(Settings(google_api_key=None))


class StructuredFake(FakeMessagesListChatModel):
    """A fake chat model whose structured output is a fixed PlanDrafts."""

    answer: Any = None
    seen: list[Any] = Field(default_factory=list)

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        from langchain_core.runnables import RunnableLambda

        def respond(messages: Any) -> Any:
            self.seen.append(messages)
            return self.answer

        return RunnableLambda(respond)


async def test_langchain_generator_sends_prompt_and_parses_answer() -> None:
    swiggy = MockSwiggyClient(seed=1)
    catalogs = await mock_catalogs(swiggy, "r_chaat", "r_momo")
    planner_input = build_planner_input(
        {"party_id": "p", "guests": party_guests(), "catalogs": catalogs, "address_id": HOME}
    )
    answer = PlanDrafts(plans=[variety_plan()]).model_dump()
    model = StructuredFake(responses=[AIMessage("unused")], answer=answer)
    drafts = await LangChainPlanGenerator(model)(planner_input)
    assert drafts.plans[0].label == "Max variety"
    system, human = model.seen[0]
    assert "never" in system.content.lower()
    assert '"ok_for"' in human.content
    assert "Asha" not in human.content
