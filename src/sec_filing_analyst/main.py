from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config, sec_client
from .analysis import analyze
from .models import AnalysisResponse, CompanyInfo, FilingSummary


# Ensure EDGAR identity is set at import time
import edgar

edgar.set_identity(config.EDGAR_IDENTITY)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate any startup state if needed
    yield


app = FastAPI(
    title="SEC Filing Analyst",
    description="US equity 10-K research analysis powered by SEC EDGAR data",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Mount built frontend if it exists
_dist_dir = Path(config.FRONTEND_DIST).resolve()
if _dist_dir.exists() and (_dist_dir / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=str(_dist_dir / "assets")), name="assets")


@app.get("/api/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/company")
async def company(ticker: str) -> CompanyInfo:
    try:
        info = sec_client.get_company_info(ticker)
    except sec_client.CompanyNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return CompanyInfo(**info)


@app.get("/api/filings")
async def filings(
    ticker: str,
    form: str = Query("10-K", description="SEC form type"),
) -> List[FilingSummary]:
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required")
    try:
        rows = sec_client.get_annual_filings(ticker)
    except sec_client.CompanyNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return [FilingSummary(**row) for row in rows]


@app.get("/api/analyze")
async def analyze_endpoint(
    ticker: str,
    accession: str | None = Query(None, description="Optional accession number; latest used if omitted"),
    periods: int = Query(5, ge=2, le=10, description="Number of annual periods to analyze"),
) -> AnalysisResponse:
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required")
    try:
        result = analyze(ticker.upper(), accession, periods)
    except sec_client.CompanyNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except sec_client.FilingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return result


# Serve index.html for root if a built frontend exists, otherwise return a simple JSON
@app.get("/")
async def root() -> Any:
    index_html = _dist_dir / "index.html"
    if index_html.exists():
        return FileResponse(str(index_html))
    return JSONResponse({
        "message": "SEC Filing Analyst API",
        "docs": "/docs",
        "example": "/api/analyze?ticker=AAPL",
    })


@app.get("/{path:path}")
async def catch_all(path: str) -> Any:
    # Only serve index.html for SPA routes; API routes are handled above
    index_html = _dist_dir / "index.html"
    if index_html.exists() and not path.startswith("api/"):
        return FileResponse(str(index_html))
    raise HTTPException(status_code=404, detail="Not found")
