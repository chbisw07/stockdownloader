from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import instruments, download

api_router = APIRouter(prefix="/api")
api_router.include_router(instruments.router)
api_router.include_router(download.router)
