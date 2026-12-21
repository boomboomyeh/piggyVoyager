import logging
import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.errors import register_error_handlers
from app.api.routes_auth import router as auth_router
from app.api.routes_config import router as config_router
from app.api.routes_geo import router as geo_router
from app.api.routes_photo import router as photo_router
from app.api.routes_places import router as places_router
from app.api.security import SecurityHeadersMiddleware
from app.bootstrap import bootstrap
from app.config import Settings

_STATIC_DIR = Path(__file__).parent / "static"
mimetypes.add_type("font/ttf", ".ttf")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
# HTTP client loggers include request URLs (API keys / signed URLs) at INFO/DEBUG.
for _logger_name in ("httpx", "httpcore", "urllib3", "botocore"):
    logging.getLogger(_logger_name).setLevel(logging.WARNING)


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await bootstrap(Settings(), app.state)
        app.state.conversion_service.start()
        try:
            yield
        finally:
            await app.state.conversion_service.stop()
            await app.state.r2_client.close()

    app = FastAPI(
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(config_router)
    app.include_router(geo_router)
    app.include_router(places_router)
    app.include_router(photo_router)
    app.mount("/", StaticFiles(directory=str(_STATIC_DIR), html=True), name="static")
    return app


app = create_app()
