from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import AsyncIterator

import pandas as pd
import yfinance as yf
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bar import Bar
from app.models.cache_state import CacheState
from app.models.instrument import Instrument
from app.services.intervals import is_intraday, normalize_interval, to_yfinance_interval
from app.services.normalize import normalize_to_nse_calendar
from app.services.timeutil import clamp_end_exclusive, parse_ist_datetime, to_utc, IST, UTC


CSV_COLUMNS = ["Open", "High", "Low", "Close", "AdjClose", "Volume"]

# When the request end is near "now", we refresh the tail window to avoid staleness.
TAIL_REFRESH_WINDOW = {
    "1d": pd.Timedelta(days=10),
    "1h": pd.Timedelta(days=7),
    "30m": pd.Timedelta(days=7),
    "15m": pd.Timedelta(days=5),
    "5m": pd.Timedelta(days=5),
    "1m": pd.Timedelta(days=2),
}


async def _resolve_instrument(session: AsyncSession, exchange: str, symbol_or_name: str) -> Instrument:
    ex = exchange.upper()
    q = symbol_or_name.strip()

    # First try exact symbol match
    stmt = select(Instrument).where(Instrument.exchange == ex).where(Instrument.symbol == q.upper())
    res = await session.execute(stmt)
    inst = res.scalar_one_or_none()
    if inst:
        return inst

    # Otherwise, best-effort name/symbol partial match
    stmt = (
        select(Instrument)
        .where(Instrument.exchange == ex)
        .where((Instrument.symbol.ilike(f"%{q}%")) | (Instrument.name.ilike(f"%{q}%")))
        .order_by(Instrument.symbol.asc())
        .limit(1)
    )
    res = await session.execute(stmt)
    inst = res.scalar_one_or_none()
    if not inst:
        raise HTTPException(status_code=404, detail=f"Instrument not found in {ex}. Try refreshing instruments.")
    return inst


async def _fetch_from_yfinance(inst: Instrument, interval: str, start_utc: datetime, end_utc: datetime) -> pd.DataFrame:
    yf_interval = to_yfinance_interval(interval)
    t = yf.Ticker(inst.yf_ticker)
    hist = t.history(interval=yf_interval, start=start_utc, end=end_utc, auto_adjust=False)
    if hist is None or hist.empty:
        return pd.DataFrame(columns=CSV_COLUMNS)

    # yfinance columns: Open High Low Close Volume Dividends Stock Splits (Adj Close may be present)
    df = hist.copy()

    # Build AdjClose
    if "Adj Close" in df.columns:
        df.rename(columns={"Adj Close": "AdjClose"}, inplace=True)
    elif "Close" in df.columns:
        df["AdjClose"] = df["Close"]

    df = df.rename(
        columns={
            "Open": "Open",
            "High": "High",
            "Low": "Low",
            "Close": "Close",
            "Volume": "Volume",
        }
    )

    keep = [c for c in CSV_COLUMNS if c in df.columns]
    df = df[keep]

    # Index timezone normalization
    if df.index.tz is None:
        # assume UTC
        df.index = df.index.tz_localize("UTC")
    else:
        df.index = df.index.tz_convert("UTC")

    return df


async def _recompute_cache_state(session: AsyncSession, inst_id: int, interval: str) -> None:
    interval = normalize_interval(interval)

    stmt = (
        select(func.min(Bar.ts), func.max(Bar.ts))
        .where(Bar.instrument_id == inst_id)
        .where(Bar.interval == interval)
    )
    res = await session.execute(stmt)
    min_ts, max_ts = res.one()

    if min_ts is None or max_ts is None:
        return

    cs_stmt = insert(CacheState).values(
        {
            "instrument_id": inst_id,
            "interval": interval,
            "min_ts_cached": min_ts,
            "max_ts_cached": max_ts,
            "last_updated_at": datetime.now(tz=pd.Timestamp.utcnow().tz),
        }
    )
    cs_stmt = cs_stmt.on_conflict_do_update(
        index_elements=[CacheState.instrument_id, CacheState.interval],
        set_={
            "min_ts_cached": min_ts,
            "max_ts_cached": max_ts,
            "last_updated_at": datetime.now(tz=pd.Timestamp.utcnow().tz),
        },
    )
    await session.execute(cs_stmt)


async def _upsert_bars(session: AsyncSession, inst_id: int, interval: str, df_utc: pd.DataFrame) -> int:
    if df_utc.empty:
        return 0

    interval = normalize_interval(interval)

    rows = []
    for ts, row in df_utc.iterrows():
        rows.append(
            {
                "instrument_id": inst_id,
                "interval": interval,
                "ts": ts.to_pydatetime(),
                "open": float(row.get("Open")) if pd.notna(row.get("Open")) else None,
                "high": float(row.get("High")) if pd.notna(row.get("High")) else None,
                "low": float(row.get("Low")) if pd.notna(row.get("Low")) else None,
                "close": float(row.get("Close")) if pd.notna(row.get("Close")) else None,
                "adjclose": float(row.get("AdjClose")) if pd.notna(row.get("AdjClose")) else None,
                "volume": int(row.get("Volume")) if pd.notna(row.get("Volume")) else None,
            }
        )

    inserted = 0
    for chunk_start in range(0, len(rows), 2000):
        chunk = rows[chunk_start : chunk_start + 2000]
        stmt = insert(Bar).values(chunk)
        stmt = stmt.on_conflict_do_nothing(index_elements=[Bar.instrument_id, Bar.interval, Bar.ts])
        await session.execute(stmt)
        inserted += len(chunk)

    await _recompute_cache_state(session=session, inst_id=inst_id, interval=interval)
    await session.commit()

    return inserted


async def _load_bars_df(session: AsyncSession, inst_id: int, interval: str, start_utc: datetime, end_utc: datetime) -> pd.DataFrame:
    interval = normalize_interval(interval)

    stmt = (
        select(Bar.ts, Bar.open, Bar.high, Bar.low, Bar.close, Bar.adjclose, Bar.volume)
        .where(Bar.instrument_id == inst_id)
        .where(Bar.interval == interval)
        .where(Bar.ts >= start_utc)
        .where(Bar.ts < end_utc)
        .order_by(Bar.ts.asc())
    )
    res = await session.execute(stmt)
    rows = res.all()

    if not rows:
        return pd.DataFrame(columns=CSV_COLUMNS)

    df = pd.DataFrame(
        [
            {
                "ts": r[0],
                "Open": r[1],
                "High": r[2],
                "Low": r[3],
                "Close": r[4],
                "AdjClose": r[5],
                "Volume": r[6],
            }
            for r in rows
        ]
    )
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df = df.set_index("ts")
    return df


async def _get_cache_state(session: AsyncSession, inst_id: int, interval: str) -> CacheState | None:
    interval = normalize_interval(interval)
    stmt = select(CacheState).where(CacheState.instrument_id == inst_id).where(CacheState.interval == interval)
    res = await session.execute(stmt)
    return res.scalar_one_or_none()


def _as_utc_aware(dt: datetime) -> datetime:
    # SQLite often returns naive datetimes; treat them as UTC.
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _compute_missing_segments(
    start_utc: datetime,
    end_utc: datetime,
    cache: CacheState | None,
    interval: str,
) -> list[tuple[datetime, datetime]]:
    # Return list of [start,end) UTC segments to fetch.
    interval = normalize_interval(interval)

    if cache is None or cache.min_ts_cached is None or cache.max_ts_cached is None:
        return [(start_utc, end_utc)]

    cmin = _as_utc_aware(cache.min_ts_cached)
    cmax = _as_utc_aware(cache.max_ts_cached)

    segs: list[tuple[datetime, datetime]] = []

    # Missing head
    if start_utc < cmin:
        segs.append((start_utc, min(end_utc, cmin)))

    # Missing tail
    if end_utc > cmax:
        segs.append((max(start_utc, cmax), end_utc))

    # Tail refresh: if requested end is near now, refresh a trailing window regardless of cache state.
    now_utc = datetime.now(tz=UTC)
    refresh_window = TAIL_REFRESH_WINDOW.get(interval, pd.Timedelta(days=2) if is_intraday(interval) else pd.Timedelta(days=10))

    if end_utc >= (now_utc - refresh_window):
        tail_start = max(start_utc, end_utc - refresh_window)
        segs.append((tail_start, end_utc))

    # Normalize & de-dup overlapping segments
    segs = [(a, b) for (a, b) in segs if b > a]
    segs.sort(key=lambda x: x[0])
    merged: list[tuple[datetime, datetime]] = []
    for a, b in segs:
        if not merged:
            merged.append((a, b))
            continue
        la, lb = merged[-1]
        if a <= lb:
            merged[-1] = (la, max(lb, b))
        else:
            merged.append((a, b))

    return merged


async def get_normalized_frame(
    session: AsyncSession,
    symbol_or_name: str,
    exchange: str,
    interval: str,
    start_ist: str,
    end_ist: str | None,
) -> tuple[Instrument, pd.DataFrame, datetime, datetime]:
    interval = normalize_interval(interval)

    inst = await _resolve_instrument(session=session, exchange=exchange, symbol_or_name=symbol_or_name)

    start_dt_ist = parse_ist_datetime(start_ist)
    end_dt_ist = clamp_end_exclusive(parse_ist_datetime(end_ist) if end_ist else None)

    if end_dt_ist <= start_dt_ist:
        raise HTTPException(status_code=400, detail="end must be after start")

    start_utc = to_utc(start_dt_ist)
    end_utc = to_utc(end_dt_ist)

    cache = await _get_cache_state(session=session, inst_id=inst.id, interval=interval)
    missing = _compute_missing_segments(start_utc=start_utc, end_utc=end_utc, cache=cache, interval=interval)

    for seg_start, seg_end in missing:
        df_utc = await _fetch_from_yfinance(inst=inst, interval=interval, start_utc=seg_start, end_utc=seg_end)
        await _upsert_bars(session=session, inst_id=inst.id, interval=interval, df_utc=df_utc)

    cached_df_utc = await _load_bars_df(session=session, inst_id=inst.id, interval=interval, start_utc=start_utc, end_utc=end_utc)

    # Convert to IST for normalization
    if cached_df_utc.index.tz is None:
        cached_df_utc.index = cached_df_utc.index.tz_localize("UTC")
    cached_df_ist = cached_df_utc.copy()
    cached_df_ist.index = cached_df_ist.index.tz_convert(IST)

    norm = normalize_to_nse_calendar(
        df=cached_df_ist,
        interval=interval,
        start_ist=start_dt_ist,
        end_ist_exclusive=end_dt_ist,
    )

    return inst, norm, start_dt_ist, end_dt_ist


async def build_csv_stream(
    session: AsyncSession,
    symbol_or_name: str,
    exchange: str,
    interval: str,
    start_ist: str,
    end_ist: str | None,
) -> tuple[AsyncIterator[bytes], str]:
    inst, norm, start_dt_ist, end_dt_ist = await get_normalized_frame(
        session=session,
        symbol_or_name=symbol_or_name,
        exchange=exchange,
        interval=interval,
        start_ist=start_ist,
        end_ist=end_ist,
    )

    interval = normalize_interval(interval)

    # CSV output: include timestamp as first column (IST)
    out = norm.copy()
    out.insert(0, "Timestamp", out.index)

    filename = f"{inst.symbol}_{inst.exchange}_{interval}_{start_dt_ist.date()}_{(end_dt_ist.date())}.csv"

    async def streamer() -> AsyncIterator[bytes]:
        # Stream CSV in one shot for now (ranges are moderate). We can chunk later.
        buf = io.StringIO()
        out.to_csv(buf, index=False)
        yield buf.getvalue().encode("utf-8")

    return streamer(), filename
