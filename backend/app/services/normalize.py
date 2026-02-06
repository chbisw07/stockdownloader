from __future__ import annotations

from datetime import datetime

import pandas as pd
import pandas_market_calendars as mcal

from app.services.intervals import normalize_interval
from app.services.timeutil import IST


def _nse_calendar():
    return mcal.get_calendar("XNSE")


def normalize_to_nse_calendar(
    df: pd.DataFrame,
    interval: str,
    start_ist: datetime,
    end_ist_exclusive: datetime,
) -> pd.DataFrame:
    """Normalize bars to NSE trading calendar.

    - Inputs/outputs indexed by IST timestamps.
    - Missing bars are forward-filled; Volume for filled rows is set to 0.

    Expected columns: Open,High,Low,Close,AdjClose,Volume
    """
    interval = normalize_interval(interval)

    if df.empty:
        # Create an empty normalized frame with correct columns and index
        idx = _expected_index(interval, start_ist, end_ist_exclusive)
        out = pd.DataFrame(index=idx, columns=["Open", "High", "Low", "Close", "AdjClose", "Volume"])
        out["Volume"] = out["Volume"].astype("float")
        return out

    # Ensure index is tz-aware IST
    if df.index.tz is None:
        df.index = df.index.tz_localize(IST)
    else:
        df.index = df.index.tz_convert(IST)

    df = df.sort_index()

    # Daily bars from yfinance are typically date-stamped (00:00 IST). Normalize the index
    # to dates before reindexing so we can later label the rows at market open (09:15).
    if interval == "1d":
        df = df.copy()
        df.index = df.index.normalize()

    idx = _expected_index(interval, start_ist, end_ist_exclusive)
    out = df.reindex(idx)

    # Forward-fill price columns
    for c in ["Open", "High", "Low", "Close", "AdjClose"]:
        if c in out.columns:
            out[c] = out[c].ffill()

    # Volume: 0 where row was filled (i.e., missing in original)
    if "Volume" in out.columns:
        missing_mask = out["Volume"].isna()
        out.loc[missing_mask, "Volume"] = 0

    # For fully filled rows with no prices available (if start is before first known point),
    # leave as NaN except Volume=0.

    # Label daily rows at NSE market open (09:15 IST) to match the intuitive session timestamp.
    if interval == "1d" and len(out.index) > 0:
        out = out.copy()
        out.index = out.index + pd.Timedelta(hours=9, minutes=15)

    return out


def _expected_index(interval: str, start_ist: datetime, end_ist_exclusive: datetime) -> pd.DatetimeIndex:
    cal = _nse_calendar()

    # We generate schedule in calendar's timezone (IST) via tz-aware inputs.
    schedule = cal.schedule(start_date=start_ist.date(), end_date=(end_ist_exclusive.date()))

    # schedule columns are tz-aware; convert to IST explicitly
    opens = schedule["market_open"].dt.tz_convert(IST)
    closes = schedule["market_close"].dt.tz_convert(IST)

    if interval == "1d":
        # Use session *dates* at 00:00 IST (matches yfinance daily bars which are date-based)
        session_dates = schedule.index
        idx = pd.DatetimeIndex(pd.to_datetime(session_dates)).tz_localize(IST)
        idx = idx[(idx >= start_ist) & (idx < end_ist_exclusive)]
        return idx

    # Intraday frequency
    freq = {
        "1m": "1min",
        "2m": "2min",
        "5m": "5min",
        "15m": "15min",
        "30m": "30min",
        "1h": "60min",
        "90m": "90min",
    }.get(interval)
    if freq is None:
        raise ValueError(f"Normalization not implemented for interval={interval}")

    parts: list[pd.DatetimeIndex] = []
    for o, c in zip(opens, closes, strict=False):
        # Build bar timestamps anchored at open, left-closed, right-open
        # Many datasets use bar labels at the timestamp itself; we keep a simple range.
        rng = pd.date_range(start=o, end=c, freq=freq, inclusive="left")
        parts.append(rng)

    if not parts:
        return pd.DatetimeIndex([])

    idx = parts[0].append(parts[1:])
    idx = idx[(idx >= start_ist) & (idx < end_ist_exclusive)]
    return idx
