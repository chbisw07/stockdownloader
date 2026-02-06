from __future__ import annotations

import os

from sqlalchemy import text

from app.core.config import settings
from app.core.db import engine
from app.models.base import Base
import app.models  # noqa: F401  (ensure models are registered)


async def ensure_data_dir() -> None:
    os.makedirs(os.path.dirname(settings.sqlite_path), exist_ok=True)


async def init_db() -> None:
    """Lightweight bootstrap for dev.

    We will switch to Alembic migrations once the schema stabilizes.
    """
    await ensure_data_dir()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Pragmas for local performance
        await conn.execute(text("PRAGMA journal_mode=WAL"))
        await conn.execute(text("PRAGMA synchronous=NORMAL"))
