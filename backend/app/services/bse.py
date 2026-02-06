from __future__ import annotations

import requests
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.instrument import Instrument
from app.services.instruments import BSE_LIST_SCRIP_URL, _mk_yf_ticker


async def refresh_bse_instruments(session: AsyncSession) -> int:
    # Use BSE public JSON API backing the "List of Scrips" page.
    params = {
        "segment": "Equity",
        "status": "Active",
        "Group": "",
        "Scripcode": "",
    }
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://www.bseindia.com/",
    }
    r = requests.get(BSE_LIST_SCRIP_URL, params=params, headers=headers, timeout=60)
    r.raise_for_status()
    data = r.json()

    rows = []
    for item in data:
        symbol = str(item.get("scrip_id") or "").strip().upper()
        name = str(item.get("Scrip_Name") or "").strip()
        if not symbol or not name:
            continue
        rows.append(
            {
                "exchange": "BSE",
                "symbol": symbol,
                "name": name,
                "yf_ticker": _mk_yf_ticker("BSE", symbol),
            }
        )

    upserted = 0
    for chunk_start in range(0, len(rows), 2000):
        chunk = rows[chunk_start : chunk_start + 2000]
        stmt = insert(Instrument).values(chunk)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Instrument.exchange, Instrument.symbol],
            set_={"name": stmt.excluded.name, "yf_ticker": stmt.excluded.yf_ticker},
        )
        await session.execute(stmt)
        upserted += len(chunk)

    await session.commit()
    return upserted
