from fastapi import APIRouter

from app.api import agent, auth, health, host, parties

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(parties.router)
api_router.include_router(host.router)
api_router.include_router(agent.router)
