"""FastAPI entrypoint. Wires routes together.

Run locally:
    uvicorn app.main:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import close_pool, get_pool
from app.routes.eval import router as eval_router
from app.routes.ingest import router as ingest_router
from app.routes.query import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Open the pool eagerly so startup fails loudly if DB is unreachable.
    get_pool()
    yield
    close_pool()


app = FastAPI(title="rag-sandbox", version="0.1.0", lifespan=lifespan)
app.include_router(ingest_router)
app.include_router(query_router)
app.include_router(eval_router)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}
