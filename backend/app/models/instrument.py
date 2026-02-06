from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Instrument(Base):
    __tablename__ = "instruments"
    __table_args__ = (
        UniqueConstraint("exchange", "symbol", name="uq_instruments_exchange_symbol"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # "NSE" or "BSE"
    exchange: Mapped[str] = mapped_column(String(8), index=True)

    # Exchange symbol (e.g., HAL)
    symbol: Mapped[str] = mapped_column(String(64), index=True)

    # Human-friendly name
    name: Mapped[str] = mapped_column(String(256), index=True)

    # yfinance ticker (e.g., HAL.NS / HAL.BO)
    yf_ticker: Mapped[str] = mapped_column(String(128), index=True)
