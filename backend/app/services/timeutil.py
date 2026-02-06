from __future__ import annotations

from datetime import datetime, time, timedelta

from dateutil import parser
import pytz


IST = pytz.timezone("Asia/Kolkata")
UTC = pytz.utc


def parse_ist_datetime(value: str) -> datetime:
    """Parse a date or datetime string as IST.

    - If only a date is provided, time defaults to 00:00 IST.
    - If timezone is provided, it will be converted to IST.
    """
    dt = parser.parse(value)
    if dt.tzinfo is None:
        dt = IST.localize(dt)
    else:
        dt = dt.astimezone(IST)
    return dt


def ist_today_exclusive_range_end() -> datetime:
    """Return IST start-of-today (00:00) as the exclusive end bound."""
    now_ist = datetime.now(tz=IST)
    start_today = datetime.combine(now_ist.date(), time.min)
    return IST.localize(start_today)


def to_utc(dt_ist: datetime) -> datetime:
    return dt_ist.astimezone(UTC)


def to_ist(dt_utc: datetime) -> datetime:
    return dt_utc.astimezone(IST)


def clamp_end_exclusive(end_ist: datetime | None) -> datetime:
    return end_ist if end_ist is not None else ist_today_exclusive_range_end()
