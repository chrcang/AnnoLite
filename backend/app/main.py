import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from loguru import logger
from app.core.config import settings
from app.core.exceptions import BusinessError, business_error_handler, global_exception_handler
from app.middleware.csrf import CSRFMiddleware
from app.api.routes import auth, users, projects, text_items, annotations, stats, exports

# Configure loguru
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG" if settings.env == "development" else "INFO",
    colorize=True,
)
logger.add(
    "logs/app.log",
    rotation="10 MB",
    retention="7 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="INFO",
    encoding="utf-8",
)

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.env != "production":
        try:
            from alembic.config import Config
            from alembic import command
            import os
            alembic_cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
            command.upgrade(alembic_cfg, "head")
            logger.info("Alembic migration completed")
        except Exception:
            logger.exception("Alembic migration failed; application startup aborted")
            raise
    logger.info("Application started, environment={}", settings.env)
    yield


app = FastAPI(title="简易数据标注工作台", version="1.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    expose_headers=["X-CSRF-Token"],
)

# CSRF protection (double-submit cookie, disabled in test environment)
app.add_middleware(CSRFMiddleware, enabled=settings.env != "test")

# Exception handlers
app.add_exception_handler(BusinessError, business_error_handler)
app.add_exception_handler(Exception, global_exception_handler)

# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(text_items.router, prefix="/api/v1")
app.include_router(annotations.router, prefix="/api/v1")
app.include_router(stats.router, prefix="/api/v1")
app.include_router(exports.router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
