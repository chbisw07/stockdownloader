from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, UniqueConstraint, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Bar(Base):
    __tablename__ = "bars"
    __table_args__ = (
        UniqueConstraint("instrument_id", "interval", "ts", name="uq_bars_instr_interval_ts"),
        Index("ix_bars_instr_interval_ts", "instrument_id", "interval", "ts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    instrument_id: Mapped[int] = mapped_column(ForeignKey("instruments.id"), index=True)

    # e.g. "1m", "5m", "1h", "1d"
    interval: Mapped[str] = mapped_column(String(8), index=True)

    # Timestamp stored in UTC
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    open: Mapped[float | None] = mapped_column(Float)
    high: Mapped[float | None] = mapped_column(Float)
    low: Mapped[float | None] = mapped_column(Float)
    close: Mapped[float | None] = mapped_column(Float)
    adjclose: Mapped[float | None] = mapped_column(Float)
    volume: Mapped[int | None] = mapped_column(Integer)
