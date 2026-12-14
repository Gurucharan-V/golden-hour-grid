"""
Golden Hour Grid - FastAPI Backend
PanIIT x CoERS IIT Madras Road Safety Hackathon 2027
Theme 3: Emergency Care that Saves Crash Victims
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import structlog

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api.v1.router import router as api_v1_router

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("starting_golden_hour_grid")
    await init_db()
    logger.info("database_initialized")
    yield
    await close_db()
    logger.info("shutdown_complete")


app = FastAPI(
    title="Golden Hour Grid API",
    description="Trauma desert mapping and multi-channel emergency response for NH-32 Chennai-Trichy corridor",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "golden-hour-grid"}


@app.get("/")
async def root():
    return {
        "name": "Golden Hour Grid",
        "description": "Trauma desert mapping and multi-channel emergency response",
        "hackathon": "PanIIT x CoERS IIT Madras Road Safety Hackathon 2027",
        "theme": "Theme 3: Emergency Care that Saves Crash Victims",
        "corridor": "NH-32 Chennai to Tiruchirappalli",
        "version": "1.0.0",
        "docs": "/docs"
    }