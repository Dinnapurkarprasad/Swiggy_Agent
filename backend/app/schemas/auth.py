"""Request/response models for sign-in endpoints."""

import uuid

from pydantic import BaseModel, Field


class GoogleLogin(BaseModel):
    # The ID token Google's sign-in button hands to the frontend (it calls it "credential").
    credential: str = Field(min_length=1, max_length=4096)


class UserOut(BaseModel):
    """What the frontend may know about the logged-in host. Never includes google_sub."""

    id: uuid.UUID
    email: str
    name: str | None


class DevLogin(BaseModel):
    """Local demo sign-in (DEV_LOGIN_ENABLED=true and APP_ENV=local only)."""

    name: str = Field(default="Demo host", min_length=1, max_length=100)


class AuthConfig(BaseModel):
    """Public sign-in settings the frontend needs to draw the sign-in screen."""

    google_client_id: str | None  # public value, safe to send to the browser
    dev_login: bool
