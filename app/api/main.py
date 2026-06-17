from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.admin import router as admin_router
from app.api.routes.articles import router as articles_router
from app.api.routes.assistants import router as assistants_router
from app.api.routes.cases import router as cases_router
from app.api.routes.cleanup import router as cleanup_router
from app.api.routes.experts import router as experts_router
from app.api.routes.feedback import router as feedback_router
from app.api.routes.generations import router as generations_router
from app.api.routes.health import router as health_router
from app.api.routes.memories import router as memories_router
from app.api.routes.scripts import router as scripts_router
from app.api.routes.search import router as search_router
from app.api.routes.ui import router as ui_router
from app.config import get_settings
from app.observability.logging import configure_logging
from app.version import __version__


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=__version__,
    debug=settings.app_debug,
    lifespan=lifespan,
)
app.include_router(health_router)
app.include_router(ui_router)
app.include_router(assistants_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(articles_router, prefix="/api/v1")
app.include_router(scripts_router, prefix="/api/v1")
app.include_router(cases_router, prefix="/api/v1")
app.include_router(cleanup_router, prefix="/api/v1")
app.include_router(experts_router, prefix="/api/v1")
app.include_router(generations_router, prefix="/api/v1")
app.include_router(feedback_router, prefix="/api/v1")
app.include_router(memories_router, prefix="/api/v1")
app.include_router(search_router, prefix="/api/v1")
