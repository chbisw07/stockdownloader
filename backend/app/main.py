from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.router import api_router
from app.services.bootstrap import init_db


app = FastAPI(title=settings.app_name)

# Dev CORS (React dev server)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup() -> None:
    await init_db()


app.include_router(api_router)


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "app": settings.app_name}
