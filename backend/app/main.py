"""FastAPI application factory: API routers plus SPA static serving."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware

from .api import api_router
from .config import OIDC_FLOW_COOKIE, get_settings
from .db import dispose_engine, session_factory
from .log import setup_logging
from .migrate import run_migrations
from .ratelimit import limiter
from .seed import run_seed

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_migrations()
    with session_factory()() as session:
        run_seed(session)
    yield
    dispose_engine()


def create_app() -> FastAPI:
    setup_logging()
    settings = get_settings()
    app = FastAPI(lifespan=lifespan)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.oidc_state_secret.get_secret_value(),
        session_cookie=OIDC_FLOW_COOKIE,
        max_age=600,
        same_site="lax",
        https_only=settings.secure_cookies,
    )
    app.add_middleware(GZipMiddleware)
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        logger.warning(
            "rate limit exceeded: ip=%s endpoint=%s", get_remote_address(request), request.url.path
        )
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Try again later."},
            headers={"Retry-After": "60"},
        )

    app.include_router(api_router)

    static_dir: Path = settings.static_dir.resolve()

    @app.get("/{path:path}")
    def serve_static(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        try:
            file_path = (static_dir / path).resolve(strict=False)
            file_path.relative_to(static_dir)
        except ValueError:
            raise HTTPException(404, "Not found") from None

        if path.startswith("assets/"):
            # Built files carry a content hash in their name. After a deployment an open tab
            # may ask for one that is gone; the SPA page would be a wrong answer to that.
            if not file_path.is_file():
                raise HTTPException(404, "Not found")
            return FileResponse(
                file_path, headers={"Cache-Control": "public, max-age=31536000, immutable"}
            )
        return FileResponse(file_path if file_path.is_file() else static_dir / "index.html")

    return app


app = create_app()
