from starlette import routing
from contextlib import asynccontextmanager

from backend.core.exception_handler import APIError, api_error_handler, global_exception_handler
from backend.core.logging import setup_logging
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from backend.core.logging import api_logger
from backend.models.api import ErrorResponse
from backend.routers.occurrence_router import occurrence_router
from backend.routers.taxon_router import taxon_router
from backend.routers.ranking_router import ranking_router
from backend.routers.download_router import download_router
from backend.routers.region_router import region_router
from backend.routers.versions_router import db_versions_router
from backend.config import get_settings
from psycopg_pool import AsyncConnectionPool
from fastapi.middleware.cors import CORSMiddleware


# Load environment variables from .env
settings = get_settings()

# Set up loggers
setup_logging()
api_logger.info("Started API logger...")


# FastAPI new lifescycle management style
@asynccontextmanager
async def lifespan(app: FastAPI):
    api_logger.info("Opening DB pool...")
    # Startup logic
    # Make database connection available to all routes (with dict_row factory)
    dsn = (
        f'dbname={settings.database.name} '
        f'user={settings.database.user} '
        f'password={settings.database.password} '
        f'host={settings.database.host} '
        f'port={settings.database.port}'
    )

    app.state.db_pool = AsyncConnectionPool(
        conninfo=dsn,
        min_size=5,
        max_size=30,
        open=False
    )
    try:
        await app.state.db_pool.open(wait=True, timeout=10)
        api_logger.info("DB pool opened successfully")
        yield
    except Exception:
        api_logger.exception("Application startup/runtime failed")
        raise
    finally:
        api_logger.info("Closing DB pool...")
        await app.state.db_pool.close()
        api_logger.info("DB pool closed")

    # Shutdown logic

    # Setup database connection close on shutdown
    if hasattr(app.state, 'db_pool'):
        await app.state.db_pool.close()


# Create FastAPI app
app = FastAPI(lifespan=lifespan, responses={
              "default": {"model": ErrorResponse}})

# Compress responses larger than 500 bytes
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors.domain],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# Add routers
app.include_router(occurrence_router, prefix='/occurrence')
app.include_router(taxon_router, prefix='/taxon')
app.include_router(ranking_router, prefix='/ranking')
app.include_router(download_router, prefix='/download')
app.include_router(region_router, prefix='/region')
app.include_router(db_versions_router, prefix='/versions')

# Register exception handler
app.add_exception_handler(APIError, api_error_handler)
app.add_exception_handler(Exception, global_exception_handler)

# Print routes (for startup debugging)
api_logger.debug("Routes:")
for route in app.routes:
    if isinstance(route, routing.Route):
        api_logger.debug(
            f"  {route.path} - {','.join(route.methods if route.methods is not None else set())}")
