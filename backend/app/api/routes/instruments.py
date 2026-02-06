from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.schemas.instruments import InstrumentOut, InstrumentSearchResponse, RefreshResponse
from app.services.instruments import search_instruments, refresh_nse_instruments
from app.services.bse import refresh_bse_instruments

router = APIRouter(prefix="/instruments", tags=["instruments"])


@router.get("/search", response_model=InstrumentSearchResponse)
async def instruments_search(
    q: str = Query(..., min_length=1, description="Partial company name or symbol"),
    exchange: str = Query(settings.default_exchange, description="NSE or BSE"),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
) -> InstrumentSearchResponse:
    items = await search_instruments(session=session, q=q, exchange=exchange, limit=limit)
    return InstrumentSearchResponse(items=[InstrumentOut.model_validate(i) for i in items])


@router.post("/refresh", response_model=RefreshResponse)
async def instruments_refresh(
    exchange: str = Query("NSE", description="NSE or BSE"),
    session: AsyncSession = Depends(get_session),
) -> RefreshResponse:
    ex = exchange.upper()
    if ex == "NSE":
        n = await refresh_nse_instruments(session=session)
        return RefreshResponse(ok=True, message="Refreshed NSE instruments", upserted=n)
    if ex == "BSE":
        n = await refresh_bse_instruments(session=session)
        return RefreshResponse(ok=True, message="Refreshed BSE instruments", upserted=n)

    return RefreshResponse(ok=False, message="Unsupported exchange")
