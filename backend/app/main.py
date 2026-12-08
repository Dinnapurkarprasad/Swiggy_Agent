from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agent import get_agent_runner
from app.api.router import api_router
from app.config import get_settings
from app.log import configure_logging, get_logger

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    log.info("startup", extra={"status": f"env={settings.app_env} swiggy={settings.swiggy_mode}"})
    yield
    # Stop background agent runs cleanly (their state is in the checkpointer).
    await get_agent_runner().shutdown()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Swiggy Party Agent", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,  # the browser must send the login cookie to the API
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


app = create_app()
