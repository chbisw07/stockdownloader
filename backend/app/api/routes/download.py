from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.schemas.download import CandlesResponse
from app.services.download import build_csv_stream
from app.services.candles import get_candles

router = APIRouter(prefix="/download", tags=["download"])


@router.get("/csv")
async def download_csv(
    symbol_or_name: str = Query(..., description="Symbol (e.g. HAL) or company name fragment"),
    interval: str = Query("1d", description="1m,5m,15m,30m,1h,1d"),
    start: str = Query(..., description="Start date/time in IST (e.g. 2024-01-01 or 2024-01-01 09:15)"),
    end: str | None = Query(None, description="End date/time in IST; default today (exclusive)"),
    exchange: str = Query(settings.default_exchange, description="NSE or BSE"),
    session: AsyncSession = Depends(get_session),
):
    stream, filename = await build_csv_stream(
        session=session,
        symbol_or_name=symbol_or_name,
        exchange=exchange,
        interval=interval,
        start_ist=start,
        end_ist=end,
    )

    headers = {"Content-Disposition": f"attachment; filename=\"{filename}\""}
    return StreamingResponse(stream, media_type="text/csv", headers=headers)


@router.get("/candles", response_model=CandlesResponse)
async def download_candles(
    symbol_or_name: str = Query(...),
    interval: str = Query("1d"),
    start: str = Query(...),
    end: str | None = Query(None),
    exchange: str = Query(settings.default_exchange),
    session: AsyncSession = Depends(get_session),
) -> CandlesResponse:
    return await get_candles(
        session=session,
        symbol_or_name=symbol_or_name,
        exchange=exchange,
        interval=interval,
        start_ist=start,
        end_ist=end,
    )
