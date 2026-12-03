"""FastAPI application for skin scan analysis."""
import logging
from pathlib import Path
import os
from fastapi import FastAPI, UploadFile, File, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .deps import get_settings, setup_logging, CORS_ORIGINS
from .schemas import ScanResponse, HealthResponse
from .utils_io import read_image_bgr
from .scoring import to_glowscan
from ..pipeline.compose import run_scan

# Setup
settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)

MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "8"))
API_TOKEN = os.getenv("API_TOKEN", "")  # optional shared secret; set it as a Space secret


def _check_token(x_api_key: str | None):
    if API_TOKEN and x_api_key != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid API key")


# Create app
app = FastAPI(
    title="Skin Scan OSS",
    description="Production-grade skin analysis API",
    version="0.1.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return {"ok": True}


@app.post("/scan", response_model=ScanResponse)
async def scan(image: UploadFile = File(...), x_api_key: str | None = Header(default=None)):
    """
    Analyze uploaded facial image and return skin analysis results.

    Returns:
    - scores: Dict of category scores [0, 1]
    - overlays: Dict of base64-encoded PNG heatmap overlays
    - regions: List of detected facial regions
    """
    try:
        _check_token(x_api_key)
        # Read image
        image_data = await image.read()
        logger.info(f"Received image: {image.filename}, size: {len(image_data)} bytes")

        # Check size
        if len(image_data) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail=f"Image too large. Max size: {MAX_UPLOAD_MB:g}MB"
            )

        # Convert to BGR
        img_bgr = read_image_bgr(image_data)
        logger.info(f"Image shape: {img_bgr.shape}")

        # Run scan pipeline
        result = run_scan(img_bgr)
        logger.info(f"Scan complete. Scores: {result['scores']}")

        return result

    except HTTPException:
        raise

    except ValueError as e:
        logger.error(f"Scan error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.exception(f"Unexpected error during scan: {e}")
        raise HTTPException(status_code=500, detail="Internal server error during scan")


@app.post("/analyze")
async def analyze(image: UploadFile = File(...), x_api_key: str | None = Header(default=None)):
    """Same scan, but returns GlowScan-ready scores (0-100, higher = healthier) + overlays by label."""
    result = await scan(image, x_api_key)
    scores, keys = to_glowscan(result["scores"])
    return {
        "scores": scores,
        "overlays": {label: result["overlays"][k] for label, k in keys.items() if k in result["overlays"]},
        "regions": result["regions"],
        "raw": result["scores"],
    }


@app.get("/")
async def root():
    """Serve the demo web UI."""
    web_dir = Path(__file__).parent.parent.parent / "web"
    index_file = web_dir / "client.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "Skin Scan API is running. Visit /docs for API documentation."}


# Mount static files for web UI
try:
    web_dir = Path(__file__).parent.parent.parent / "web"
    if web_dir.exists():
        app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")
except Exception as e:
    logger.warning(f"Could not mount web directory: {e}")


@app.on_event("startup")
async def startup_event():
    """Log startup."""
    logger.info(f"Starting Skin Scan API in {settings.env} mode")


@app.on_event("shutdown")
async def shutdown_event():
    """Log shutdown."""
    logger.info("Shutting down Skin Scan API")
