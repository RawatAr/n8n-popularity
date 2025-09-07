from __future__ import annotations
from typing import List
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from .models import Workflow, QueryFilters
from .storage import store
from .scheduler import start_scheduler, run_collection_once
from .services.config import SEED_KEYWORDS
from threading import Thread

app = FastAPI(title="n8n Workflow Popularity API", version="1.0.0")


@app.on_event("startup")
async def on_startup():
    # Prime dataset on startup, but in a separate thread to not block the server
    Thread(target=run_collection_once, args=(SEED_KEYWORDS,)).start()
    start_scheduler()


@app.get("/health")
async def health():
    return {"status": "ok", "items": store.count()}


@app.get("/workflows", response_model=List[Workflow])
async def list_workflows(
    platform: str | None = Query(None, description="YouTube | Forum | Google"),
    country: str | None = Query(None, description="US | IN"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    return store.list(platform, country, limit, offset)


@app.get("/stats")
async def stats():
    return store.summary()


@app.post("/collect/now")
async def collect_now():
    added = run_collection_once(SEED_KEYWORDS)
    return {"added": added}


@app.get("/")
async def root():
    return JSONResponse(
        {
            "message": "n8n Workflow Popularity API",
            "endpoints": ["/health", "/workflows", "/stats", "/collect/now"],
        }
    )