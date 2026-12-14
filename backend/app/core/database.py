"""
Database connection and session management
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
import structlog
from app.core.config import settings

logger = structlog.get_logger()

engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

Base = declarative_base()


async def init_db():
    """Initialize database connection"""
    try:
        async with engine.begin() as conn:
            # Just verify connection
            await conn.execute(text("SELECT 1"))
    except Exception as e:
        logger.warning("database_connection_failed_on_startup", error=str(e))


async def close_db():
    """Close database connection"""
    await engine.dispose()


async def get_db() -> AsyncSession:
    """Dependency for getting DB session"""
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()