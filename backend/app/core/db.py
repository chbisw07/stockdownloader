from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


def _sqlite_url() -> str:
    # aiosqlite driver for async SQLAlchemy
    return f"sqlite+aiosqlite:///{settings.sqlite_path}"


engine: AsyncEngine = create_async_engine(
    _sqlite_url(),
    echo=False,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
