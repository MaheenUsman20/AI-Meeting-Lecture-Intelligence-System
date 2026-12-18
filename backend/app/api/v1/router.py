from fastapi import APIRouter

from app.api.v1 import analytics, auth, intelligence, recordings, users
from app.core.config import get_settings

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(recordings.router)
api_router.include_router(analytics.router)
api_router.include_router(intelligence.router)


@api_router.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@api_router.get("/config", tags=["health"])
def public_config() -> dict[str, int | list[str]]:
    settings = get_settings()
    return {
        "max_upload_bytes": settings.max_upload_bytes,
        "allowed_extensions": [".mp3", ".wav", ".m4a", ".mp4", ".mov", ".webm"],
    }
