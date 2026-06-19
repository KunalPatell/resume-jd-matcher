"""
Resume <-> JD Matcher API.

  POST /api/match    -> analyze resume vs JD (LLM or offline)
  POST /api/extract  -> upload PDF/DOCX/TXT -> plain text
  GET  /api/health   -> status + active provider
  Also serves the exported Next.js frontend (single-container deploy).

Run locally:   uvicorn main:app --reload --port 8000
HF Spaces:     Dockerfile runs uvicorn on port 7860.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import config, db
from app.routers import extract, history, match, tools

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("matcher")

app = FastAPI(title="Resume <-> JD Matcher", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init()

app.include_router(match.router)
app.include_router(extract.router)
app.include_router(history.router)
app.include_router(tools.router)


@app.get("/api/health", tags=["meta"])
async def health() -> dict:
    return {"status": "ok", "provider": config.active_provider()}


if config.STATIC_DIR.exists():
    log.info("Serving frontend from %s", config.STATIC_DIR)
    app.mount("/", StaticFiles(directory=str(config.STATIC_DIR), html=True), name="frontend")
else:
    log.warning("Static dir %s not found - API only. Build the frontend to serve UI.", config.STATIC_DIR)

    @app.get("/", tags=["meta"])
    async def root() -> dict:
        return {"message": "Resume<->JD Matcher API running.", "docs": "/docs"}
