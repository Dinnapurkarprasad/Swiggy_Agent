"""The LLM boundary. The only thing the LLM does in this agent is pick dishes.

- It is called with `with_structured_output(PlanDrafts)`, so it returns validated JSON.
- It is never given tools. It can't search Swiggy, touch the cart or place orders; the
  nodes do that in code (CLAUDE.md §3.1).
- It only sees PlannerInput: trimmed menus and guest constraints by id, no names.

PlanGenerator is a Protocol so tests can pass a fake and the provider can change via env.
"""

from typing import Any, Protocol

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.prompts import SYSTEM_PROMPT, render_input
from app.config import Settings, get_settings
from app.models.enums import LLMProvider
from app.planner.schema import PlanDrafts, PlannerInput


class PlanGenerator(Protocol):
    async def __call__(self, planner_input: PlannerInput) -> PlanDrafts: ...


class LangChainPlanGenerator:
    """Any LangChain chat model that supports structured output."""

    def __init__(self, model: BaseChatModel) -> None:
        self._runnable = model.with_structured_output(PlanDrafts)

    async def __call__(self, planner_input: PlannerInput) -> PlanDrafts:
        result: Any = await self._runnable.ainvoke(
            [SystemMessage(SYSTEM_PROMPT), HumanMessage(render_input(planner_input))]
        )
        return PlanDrafts.model_validate(result)


def get_plan_generator(settings: Settings | None = None) -> PlanGenerator:
    settings = settings or get_settings()
    if settings.llm_provider is LLMProvider.OFFLINE:
        from app.agent.offline_planner import OfflinePlanGenerator

        return OfflinePlanGenerator()
    if settings.llm_provider is LLMProvider.GEMINI:
        if settings.google_api_key is None:
            raise RuntimeError(
                "GOOGLE_API_KEY is not set. Add it to backend/.env, or set "
                "LLM_PROVIDER=offline to try the agent without an LLM."
            )
        # Imported here so tests and the API start without the Gemini package configured.
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0.3,
        )
        return LangChainPlanGenerator(model)
    raise NotImplementedError(f"LLM_PROVIDER={settings.llm_provider} isn't supported yet")
