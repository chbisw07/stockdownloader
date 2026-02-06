from __future__ import annotations

import csv
import io
from typing import Iterable

import requests
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.instrument import Instrument


NSE_EQUITY_LISTING_CSV = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"


def _mk_yf_ticker(exchange: str, symbol: str) -> str:
    exchange = exchange.upper()
    symbol = symbol.strip().upper()
    if exchange == "NSE":
        return f"{symbol}.NS"
    if exchange == "BSE":
        return f"{symbol}.BO"
    raise ValueError(f"Unsupported exchange: {exchange}")


async def search_instruments(session: AsyncSession, q: str, exchange: str, limit: int = 20) -> list[Instrument]:
    qn = q.strip().lower()
    ex = exchange.upper()

    stmt = (
        select(Instrument)
        .where(Instrument.exchange == ex)
        .where((Instrument.symbol.ilike(f"%{qn}%")) | (Instrument.name.ilike(f"%{qn}%")))
        .order_by(Instrument.symbol.asc())
        .limit(limit)
    )
    res = await session.execute(stmt)
    return list(res.scalars().all())


def _parse_nse_csv(content: str) -> Iterable[dict]:
    """Parse NSE EQUITY_L.csv; yields dicts for instruments."""
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        sym = (row.get("SYMBOL") or "").strip().upper()
        name = (row.get("NAME OF COMPANY") or "").strip()
        series = (row.get(" SERIES") or row.get("SERIES") or "").strip().upper()
        if not sym or not name:
            continue
        # Keep equity series only
        if series and series != "EQ":
            continue
        yield {
            "exchange": "NSE",
            "symbol": sym,
            "name": name,
            "yf_ticker": _mk_yf_ticker("NSE", sym),
        }


BSE_LIST_SCRIP_URL = "https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w"


async def refresh_nse_instruments(session: AsyncSession) -> int:
    r = requests.get(NSE_EQUITY_LISTING_CSV, timeout=30)
    r.raise_for_status()
    rows = list(_parse_nse_csv(r.text))

    upserted = 0
    for chunk_start in range(0, len(rows), 1000):
        chunk = rows[chunk_start : chunk_start + 1000]
        if not chunk:
            continue
        stmt = insert(Instrument).values(chunk)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Instrument.exchange, Instrument.symbol],
            set_={"name": stmt.excluded.name, "yf_ticker": stmt.excluded.yf_ticker},
        )
        await session.execute(stmt)
        upserted += len(chunk)

    await session.commit()
    return upserted
