# Running Stock Downloader locally (dev)

This project is a **two-process** local web app:
- **Backend**: FastAPI (Uvicorn) on `http://127.0.0.1:8000`
- **Frontend**: React + Vite on `http://127.0.0.1:5173`

All user-facing date/time semantics are **IST (Asia/Kolkata)**.

---

## 1) Prerequisites

- Python 3 (venv support)
- Node.js + npm

Project path:

```bash
cd /home/cbiswas/Documents/OpenClawProjects/stockdownloader
```

---

## 2) Backend (FastAPI)

### First-time setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### Run backend (dev)

```bash
cd backend
source .venv/bin/activate

uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Verify backend

- Health: <http://127.0.0.1:8000/health>
- Swagger docs: <http://127.0.0.1:8000/docs>

### Local database

- SQLite file is created automatically at:
  - `backend/data/app.db`

---

## 3) Frontend (React + Vite)

### First-time setup

```bash
cd frontend
npm install
```

### Run frontend (dev)

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

### Open the app

- UI: <http://127.0.0.1:5173/>

---

## 4) First use (important)

The app searches symbols from its **local SQLite instrument directory**.

1. Open the UI
2. Click **Refresh NSE List** (and/or switch to BSE and refresh)
   - NSE source: NSE EQUITY_L.csv
   - BSE source: BSE List of Scrips API
3. Search for a symbol/company (e.g., `HAL`)
4. Pick timeframe + date range
5. Click:
   - **Load Chart** (TradingView Lightweight Charts)
   - **Download CSV**

---

## 5) Notes / behavior

### Caching

- Data is cached **per (instrument, interval)** in SQLite.
- Future requests reuse the cache and only download missing ranges.
- When the request end is close to “now”, the backend refreshes a small **tail window** to avoid stale data.

### Normalization (NSE calendar)

CSV/chart output is aligned to the **NSE trading calendar** in IST:
- Daily (`1d`) rows are labeled at **09:15 IST**.
- Missing bars/days are forward-filled using the last known price.
- **Filled rows have `Volume = 0`** so you can spot non-trading/synthetic rows.

### Yahoo Finance limitations

Intraday history depth is limited for smaller intervals (e.g., `1m`, `5m`). If Yahoo doesn’t provide data for the full requested range, you may see forward-filled rows.

---

## 6) Troubleshooting

### “Firefox can’t establish a connection”

Usually means the dev servers are not running.

- Check backend:
  - <http://127.0.0.1:8000/health>
- Check frontend:
  - <http://127.0.0.1:5173/>

Restart both processes using the commands above.

### Using a different machine

If you run the servers on one machine but open the browser on another:
- `127.0.0.1` will not work.
- Start servers with `--host 0.0.0.0` and open via the host’s LAN IP.

---

## 7) Handy API endpoints

- Search instruments:
  - `GET /api/instruments/search?q=HAL&exchange=NSE`
- Refresh instruments:
  - `POST /api/instruments/refresh?exchange=NSE`
  - `POST /api/instruments/refresh?exchange=BSE`
- Download CSV:
  - `GET /api/download/csv?symbol_or_name=HAL&exchange=NSE&interval=1d&start=2025-01-01&end=2025-02-01`
- Candles for chart:
  - `GET /api/download/candles?symbol_or_name=HAL&exchange=NSE&interval=1d&start=2025-01-01&end=2025-02-01`
