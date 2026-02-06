from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, Index, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CacheState(Base):
    __tablename__ = "cache_state"
    __table_args__ = (
        UniqueConstraint("instrument_id", "interval", name="uq_cache_state_instr_interval"),
        Index("ix_cache_state_instr_interval", "instrument_id", "interval"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id"), index=True)
    interval: Mapped[str] = mapped_column(String(8), index=True)

    min_ts_cached: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    max_ts_cached: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    last_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
