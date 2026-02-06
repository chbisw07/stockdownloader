from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class InstrumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    exchange: str
    symbol: str
    name: str
    yf_ticker: str


class InstrumentSearchResponse(BaseModel):
    items: list[InstrumentOut]


class RefreshResponse(BaseModel):
    ok: bool
    message: str
    upserted: int | None = None
