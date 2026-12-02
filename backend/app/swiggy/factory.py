"""Pick the Swiggy implementation from SWIGGY_MODE: the one place the switch happens."""

from app.config import get_settings
from app.models.enums import SwiggyMode
from app.swiggy.client import SwiggyClient
from app.swiggy.mock import MockSwiggyClient


def get_swiggy_client(mode: SwiggyMode | None = None) -> SwiggyClient:
    mode = mode or get_settings().swiggy_mode
    if mode is SwiggyMode.MOCK:
        return MockSwiggyClient()
    # staging / production: RealSwiggyClient (MCP over OAuth) is built after Builders Club
    # approval, when we have access to mcp-staging.swiggy.com.
    raise NotImplementedError(f"SWIGGY_MODE={mode} needs RealSwiggyClient, which isn't built yet")
