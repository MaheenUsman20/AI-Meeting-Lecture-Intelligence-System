import time
from collections import defaultdict

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

hits: dict[str, list[float]] = defaultdict(list)


class RateLimitMiddleware:
    """Small in-memory limiter for authentication endpoints.

    Implemented as raw ASGI middleware so file streaming is not blocked.
    A shared Redis limiter belongs with the background worker.
    """

    def __init__(self, app: ASGIApp, limit: int = 10, window_seconds: int = 60) -> None:
        self.app = app
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits = hits
        self._paths = {
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/forgot-password",
            "/api/v1/auth/reset-password",
        }

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope.get("method") == "POST" and scope.get("path") in self._paths:
            client = scope.get("client")
            host = client[0] if client else "unknown"
            key = f"{host}:{scope['path']}"
            now = time.monotonic()
            recent = [stamp for stamp in self._hits[key] if now - stamp < self.window_seconds]
            if len(recent) >= self.limit:
                response = JSONResponse(
                    status_code=429,
                    content={"detail": "Too many attempts. Wait a minute and try again."},
                )
                await response(scope, receive, send)
                return
            recent.append(now)
            self._hits[key] = recent
        await self.app(scope, receive, send)
