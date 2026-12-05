"""FastAPI application entry point with ordered route mounting and SPA fallback."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import ALLOWED_CORS_ORIGINS, FRONTEND_DIST_DIR
from backend.routers import (
    attempts,
    dashboard,
    dictionary,
    drills,
    exams,
    media,
    quarantine,
    speaking,
    srs,
)

app = FastAPI(
    title="N3 Mazii Local Exam Hub",
    version="1.0.0",
    description="Local-first JLPT N3 Exam, Drill, Mazii Dictionary & Speaking Coach API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Mount all /api/* routers FIRST
app.include_router(dashboard.router)
app.include_router(exams.router)
app.include_router(drills.router)
app.include_router(attempts.router)
app.include_router(dictionary.router)
app.include_router(speaking.router)
app.include_router(srs.router)
app.include_router(quarantine.router)

# 2. Mount /media/* router SECOND
app.include_router(media.router)

# 3. Mount SPA static files & fallback LAST
_assets_dir = FRONTEND_DIST_DIR / "assets"
if _assets_dir.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="spa-assets")


@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str) -> FileResponse:
    """Serve SPA index.html for client-side routes, never masking /api/ or /media/ 404s."""
    norm = full_path.lstrip("/")
    if norm == "api" or norm.startswith("api/") or norm == "media" or norm.startswith("media/"):
        raise HTTPException(status_code=404, detail="Not found")

    if FRONTEND_DIST_DIR.is_dir():
        candidate = (FRONTEND_DIST_DIR / norm).resolve()
        dist_root = FRONTEND_DIST_DIR.resolve()
        if norm and candidate.is_relative_to(dist_root) and candidate.is_file():
            return FileResponse(str(candidate))
        index_html = FRONTEND_DIST_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(str(index_html))

    raise HTTPException(
        status_code=404,
        detail="Frontend bundle not found (build frontend/dist to serve SPA).",
    )
