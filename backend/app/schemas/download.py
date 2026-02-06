from __future__ import annotations

from pydantic import BaseModel


class Candle(BaseModel):
    # unix seconds (IST timestamp represented as epoch seconds)
    time: int
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    volume: float | int | None = None


class CandlesResponse(BaseModel):
    symbol: str
    exchange: str
    interval: str
    candles: list[Candle]
