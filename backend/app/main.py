import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import health, query
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.core.rate_limit import limiter
from app.db.session import dispose_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = get_settings()

    # Fail fast on a real misconfiguration instead of silently running with
    # auth disabled in an environment where that would actually matter.
    if settings.ENVIRONMENT == "production" and not settings.API_KEY:
        raise RuntimeError(
            "API_KEY must be set when ENVIRONMENT=production (refusing to start "
            "with authentication disabled in production)."
        )

    logger.info("Starting %s v%s [%s]", settings.APP_NAME, settings.APP_VERSION, settings.ENVIRONMENT)
    yield
    await dispose_engine()
    logger.info("Shutting down %s", settings.APP_NAME)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Text-to-SQL API with an ambiguity clarification engine, "
        "schema-aware generation, and defense-in-depth SQL safety guardrails.",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        # Safety net: routes already translate the AppError subclasses they
        # expect into proper HTTP status codes; this only fires for anything
        # unanticipated, and still avoids leaking a raw traceback.
        return JSONResponse(status_code=400, content={"detail": exc.message})

    app.include_router(health.router, prefix=settings.API_V1_PREFIX)
    app.include_router(query.router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
