from __future__ import annotations

# UI intervals -> yfinance intervals


SUPPORTED_INTERVALS: dict[str, str] = {
    "1m": "1m",
    "2m": "2m",
    "5m": "5m",
    "15m": "15m",
    "30m": "30m",
    "60m": "60m",
    "1h": "60m",
    "90m": "90m",
    "1d": "1d",
    "5d": "5d",
    "1wk": "1wk",
    "1mo": "1mo",
    "3mo": "3mo",
}


def normalize_interval(interval: str) -> str:
    key = interval.strip().lower()
    if key not in SUPPORTED_INTERVALS:
        raise ValueError(f"Unsupported interval: {interval}")
    # keep canonical key for our DB
    if key == "60m":
        return "1h"
    return key


def to_yfinance_interval(interval: str) -> str:
    key = normalize_interval(interval)
    if key == "1h":
        return "60m"
    return SUPPORTED_INTERVALS[key]


def is_intraday(interval: str) -> bool:
    key = normalize_interval(interval)
    return key.endswith("m") or key.endswith("h")
