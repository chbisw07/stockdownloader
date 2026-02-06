# Stock Downloader (NSE/BSE) — Local Web App

Local app to search NSE/BSE instruments and download historical OHLCV from Yahoo Finance (via `yfinance`), with a SQLite cache and CSV export.

## Dev (two-process)

### Backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm run dev
```

- Frontend: http://127.0.0.1:5173
- Backend:  http://127.0.0.1:8000 (health: /health)

## Policies
- User-facing timezone semantics: IST (Asia/Kolkata)
- Default exchange when ambiguous: NSE
