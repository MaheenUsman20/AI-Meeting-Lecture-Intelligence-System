import logging
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import RateLimitMiddleware
from app.models import (  # noqa: F401
    ActionItem,
    Chapter,
    Conversation,
    Embedding,
    Flashcard,
    GeneratedQuestion,
    ModelVersion,
    PasswordResetToken,
    ProcessingJob,
    Recording,
    RefreshToken,
    Speaker,
    StudyNote,
    Summary,
    TranscriptSegment,
    User,
)

logger = logging.getLogger("mindscribe")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    stop = threading.Event()
    thread: threading.Thread | None = None
    if not get_settings().disable_worker:
        from app.workers.runner import worker_loop

        thread = threading.Thread(target=worker_loop, args=(stop,), name="mindscribe-worker", daemon=True)
        thread.start()
    yield
    stop.set()
    if thread is not None:
        thread.join(timeout=2)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    app = FastAPI(title=settings.project_name, version="1.0.0", lifespan=lifespan)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_request: Request, exc: RequestValidationError) -> JSONResponse:
        messages: list[str] = []
        for error in exc.errors():
            loc = [str(part) for part in error.get("loc", []) if part not in {"body", "query", "form"}]
            prefix = f"{' '.join(loc)}: " if loc else ""
            messages.append(f"{prefix}{error.get('msg', 'Invalid value')}")
        detail = messages[0] if len(messages) == 1 else " ".join(messages)
        return JSONResponse(status_code=422, content={"detail": detail or "Invalid request."})

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(status_code=500, content={"detail": "Something went wrong. Try again."})

    site = settings.site_path
    if site is None:

        @app.get("/")
        def root() -> dict[str, str]:
            return {"name": settings.project_name, "docs": "/docs"}

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    if site is not None:
        _serve_site(app, site)
    return app


def _serve_site(app: FastAPI, site: Path) -> None:
    """Serve the built website from the same address as the API.

    Any path that is not a real file gets index.html, so page links and
    refreshes inside the single-page app keep working.
    """

    @app.get("/{path:path}", include_in_schema=False)
    def site_page(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise AppError(404, "Not found.")
        target = (site / path).resolve()
        if path and target.is_file() and target.is_relative_to(site):
            return FileResponse(target)
        return FileResponse(site / "index.html")


app = create_app()
