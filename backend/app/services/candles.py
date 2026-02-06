from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.download import Candle, CandlesResponse
from app.services.download import get_normalized_frame
from app.services.intervals import normalize_interval


def _to_unix_seconds(ts: pd.Timestamp) -> int:
    # ts is tz-aware (IST). Convert to unix seconds.
    return int(ts.timestamp())


async def get_candles(
    session: AsyncSession,
    symbol_or_name: str,
    exchange: str,
    interval: str,
    start_ist: str,
    end_ist: str | None,
) -> CandlesResponse:
    inst, norm, _, _ = await get_normalized_frame(
        session=session,
        symbol_or_name=symbol_or_name,
        exchange=exchange,
        interval=interval,
        start_ist=start_ist,
        end_ist=end_ist,
    )

    interval = normalize_interval(interval)

    # Ensure required columns
    for c in ["Open", "High", "Low", "Close", "Volume"]:
        if c not in norm.columns:
            norm[c] = None

    candles: list[Candle] = []
    for ts, row in norm.iterrows():
        if isinstance(ts, datetime):
            ts_pd = pd.Timestamp(ts)
        else:
            ts_pd = ts
        candles.append(
            Candle(
                time=_to_unix_seconds(ts_pd),
                open=None if pd.isna(row.get("Open")) else float(row.get("Open")),
                high=None if pd.isna(row.get("High")) else float(row.get("High")),
                low=None if pd.isna(row.get("Low")) else float(row.get("Low")),
                close=None if pd.isna(row.get("Close")) else float(row.get("Close")),
                volume=None if pd.isna(row.get("Volume")) else float(row.get("Volume")),
            )
        )

    return CandlesResponse(symbol=inst.symbol, exchange=inst.exchange, interval=interval, candles=candles)
