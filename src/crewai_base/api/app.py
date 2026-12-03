from collections import defaultdict, deque
from contextlib import asynccontextmanager
from threading import Lock
from time import monotonic

from fastapi import Depends, FastAPI, Request
from fastapi.openapi.utils import get_openapi
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy.exc import SQLAlchemyError

from crewai_base.bootstrap import build_registry
from crewai_base.api.deps import require_admin
from crewai_base.core.config import get_settings
from crewai_base.core.errors import AppError
from crewai_base.core.security import password_hash
from crewai_base.db.session import make_engine, make_sessions
from crewai_base.modules.auth.router import router as auth_router
from crewai_base.modules.files.router import router as files_router
from crewai_base.modules.models.router import router as models_router
from crewai_base.modules.runs.router import router as runs_router
from crewai_base.modules.system.router import router as system_router
from crewai_base.modules.usage.router import router as usage_router


def create_app(settings=None, engine=None, registry=None):
    settings = settings or get_settings()
    engine = engine or make_engine(settings)

    @asynccontextmanager
    async def lifespan(app):
        yield
        engine.dispose()

    app = FastAPI(
        title="CrewAI Base API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessions = make_sessions(engine)
    app.state.registry = registry if registry is not None else build_registry()
    app.state.dummy_password_hash = password_hash.hash("invalid-credential-placeholder")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.host_list)

    attempts = defaultdict(deque)
    lock = Lock()

    @app.middleware("http")
    async def request_boundary(request: Request, call_next):
        # Browsers must explicitly opt in to all mutations, preventing cross-origin form submissions.
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            if request.headers.get("x-requested-with") != "crewai-base":
                return JSONResponse({"error": {"code": "invalid_request", "message": "缺少请求校验头"}}, 403)
            if request.url.path in {"/api/v1/auth/login", "/api/v1/auth/setup"}:
                client = request.client.host if request.client else "unknown"
                with lock:
                    bucket = attempts[client]
                    stamp = monotonic()
                    while bucket and bucket[0] < stamp - 60:
                        bucket.popleft()
                    if len(bucket) >= 10:
                        return JSONResponse(
                            {"error": {"code": "rate_limited", "message": "尝试过于频繁，请稍后再试"}}, 429
                        )
                    bucket.append(stamp)
                    if len(attempts) > 10000:
                        attempts.clear()
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(AppError)
    async def application_error(request, exc):
        return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Pydantic errors normally echo rejected input (which can contain passwords/keys).
        return JSONResponse(
            {
                "error": {
                    "code": "validation_error",
                    "message": "参数不合法，请检查字段格式和长度",
                    "fields": [".".join(map(str, e["loc"])) for e in exc.errors()],
                }
            },
            422,
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return JSONResponse({"error": {"code": "database_unavailable", "message": "数据库暂不可用"}}, 503)

    for router in (auth_router, system_router, models_router, files_router, runs_router, usage_router):
        app.include_router(router, prefix="/api/v1")

    @app.get("/api/v1/openapi.json", dependencies=[Depends(require_admin)], include_in_schema=False)
    def schema():
        return get_openapi(title=app.title, version=app.version, routes=app.routes)

    return app
