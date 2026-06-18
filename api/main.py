"""DraftDeck HQ — APEX+ v2 read API (FastAPI).

Serves the frozen model artifacts as canonical player records. Read-only:
it never modifies or runs anything in pipeline/ or data/. Auth and write
endpoints (saved boards, need vectors) are Phase 7 — intentionally absent here.

Run:  uvicorn api.main:app --reload --port 8000   (from the project root)
"""
from __future__ import annotations
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from .data_layer import Store, ROOT

app = FastAPI(title="DraftDeck HQ — APEX+ v2", version="2.0.0")

# Dev: the Vite dev server. A private deploy (Phase 7) puts both behind the same
# origin + auth; this CORS allowance is for local development only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

store = Store()  # load once at startup


@app.get("/v2/health")
def health():
    return {"ok": True, "model_version": store.model_version,
            "data_as_of": store.data_as_of, "n_players": len(store.players)}


@app.get("/v2/meta")
def meta():
    return store.meta()


@app.get("/v2/players")
def players():
    """Full board payload (meta + all canonical records). Internal tool, single
    fetch; the client virtualizes and filters."""
    return store.players_payload()


@app.get("/v2/players/{pid}")
def player(pid: int):
    r = store.player(pid)
    if r is None:
        raise HTTPException(status_code=404, detail=f"no player with id {pid}")
    return r


@app.get("/v2/calibration")
def calibration():
    """Passthrough of calibration_bands.json — the bands behind the odds."""
    return store.calibration


@app.get("/v2/decision")
def decision():
    """Section 6 decision-layer inputs: replacement levels, the rebuilt market
    curve, Jimmy Johnson + analytics pick-value charts, and the residual SD used
    for market-implied odds. All derived from the frozen outputs."""
    return store.decision


@app.get("/v2/how-to-use")
def how_to_use():
    """Serve the project-root How-To-Use markdown verbatim for the guide page."""
    path = os.path.join(ROOT, "DraftDeck_HQ_How_To_Use.md")
    try:
        with open(path, encoding="utf-8") as fh:
            return {"markdown": fh.read()}
    except OSError:
        raise HTTPException(status_code=404, detail="How-To-Use guide not found")


# ── serve the built React SPA from the SAME origin (one Render web service) ──
# The API (/v2/*) and the UI live at one URL. Render builds web/ -> web/dist in its
# build step; locally run `npm run build` in web/. Reads model files from data/ as before.
WEB_DIST   = os.path.join(ROOT, "web", "dist")
ASSETS_DIR = os.path.join(WEB_DIST, "assets")
INDEX_HTML = os.path.join(WEB_DIST, "index.html")

if os.path.isdir(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


@app.get("/")
def root():
    if os.path.isfile(INDEX_HTML):
        return FileResponse(INDEX_HTML)
    return JSONResponse(
        {"detail": "web/dist not built — run `npm ci && npm run build` in web/ "
                   "(Render runs this in its build step). The /v2 API is up."})


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    """Client-side routing fallback: serve a real static file if one matches,
    otherwise index.html. The /v2/* API namespace is owned by the routes above
    and is never shadowed (unknown /v2 paths still 404 as API errors)."""
    if full_path == "v2" or full_path.startswith("v2/"):
        raise HTTPException(status_code=404, detail="unknown API route")
    if not os.path.isfile(INDEX_HTML):
        raise HTTPException(status_code=404, detail="web build missing")
    candidate = os.path.abspath(os.path.join(WEB_DIST, full_path))
    if (full_path and os.path.isfile(candidate)
            and os.path.commonpath([os.path.abspath(WEB_DIST), candidate]) == os.path.abspath(WEB_DIST)):
        return FileResponse(candidate)              # favicon, etc.
    return FileResponse(INDEX_HTML)                 # SPA fallback


if __name__ == "__main__":
    # Local convenience. Render uses: uvicorn api.main:app --host 0.0.0.0 --port $PORT
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
