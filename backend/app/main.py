"""Masar (مسار) — AI Traffic Congestion Solver for Arab Cities.

FastAPI application entry point.
"""

import uuid
import logging
import math
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from shapely.geometry import shape
from shapely import area as shapely_area

from app.config import settings
from app.models import (
    AnalysisRequest,
    AnalysisResult,
    AnalysisStatus,
)
from app.traffic import get_traffic_provider
from app.road_network import extract_road_network
from app.congestion import measure_congestion
from app.bottlenecks import detect_bottlenecks
from app.recommendations import generate_recommendations
from app.geocode import geocode_city

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("masar")

app = FastAPI(
    title="Masar (مسار)",
    description="AI Traffic Congestion Solver for Arab Cities",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job store (replace with Supabase in Phase 2)
jobs: dict[str, AnalysisResult] = {}


def _validate_polygon_area(polygon_geojson: dict) -> None:
    """Validate that the polygon area does not exceed the maximum."""
    try:
        polygon = shape(polygon_geojson)
        # Convert deg² to km² using the polygon's centroid latitude, since
        # degrees of longitude shrink toward the poles (~111.32 km per degree
        # of latitude; ~111.32 * cos(lat) km per degree of longitude).
        lat = polygon.centroid.y
        km_per_deg_lat = 111.32
        km_per_deg_lng = 111.32 * math.cos(math.radians(lat))
        area_km2 = shapely_area(polygon) * km_per_deg_lat * km_per_deg_lng
        if area_km2 > settings.max_area_km2:
            raise HTTPException(
                status_code=400,
                detail=f"Area exceeds maximum of {settings.max_area_km2} km². "
                       f"Selected area: {area_km2:.1f} km². Please draw a smaller area.",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid polygon: {e}")


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "mock_mode": settings.masar_mock,
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.get("/api/geocode")
async def geocode(q: str):
    """Geocode a city name (Arabic or English) via Nominatim."""
    if not q or not q.strip():
        raise HTTPException(status_code=400, detail="Query parameter 'q' is required")

    result = await geocode_city(q.strip())
    if result is None:
        raise HTTPException(status_code=404, detail=f"City not found: {q}")

    return result


@app.post("/api/analyze")
async def start_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Start a new traffic analysis job."""
    # Validate polygon
    _validate_polygon_area(request.polygon)

    job_id = str(uuid.uuid4())
    result = AnalysisResult(job_id=job_id, status=AnalysisStatus.pending)
    jobs[job_id] = result

    # Start background processing
    background_tasks.add_task(_run_analysis, job_id, request)

    return {"job_id": job_id, "status": AnalysisStatus.pending}


@app.get("/api/analyze/{job_id}")
async def get_analysis(job_id: str):
    """Get the status and results of an analysis job."""
    result = jobs.get(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return result


async def _run_analysis(job_id: str, request: AnalysisRequest):
    """Run the full analysis pipeline in the background."""
    logger.info(f"Starting analysis job {job_id} for city: {request.city}")

    try:
        # Update status to processing
        jobs[job_id].status = AnalysisStatus.processing

        # Step 1: Extract road network
        logger.info(f"Job {job_id}: Extracting road network...")
        road_network = extract_road_network(request.polygon)

        if not road_network.get("features"):
            jobs[job_id].status = AnalysisStatus.completed
            jobs[job_id].error = "No roads found in the selected area"
            logger.warning(f"Job {job_id}: No roads found")
            return

        # Step 2: Measure congestion
        logger.info(f"Job {job_id}: Measuring congestion...")
        traffic_provider = get_traffic_provider()
        congestion_segments, morning_peak, evening_peak = await measure_congestion(
            road_network, traffic_provider
        )
        jobs[job_id].congestion_segments = congestion_segments
        logger.info(
            f"Job {job_id}: Found {len(congestion_segments)} segments, "
            f"morning peak={morning_peak}h, evening peak={evening_peak}h"
        )

        # Step 3: Detect bottlenecks
        logger.info(f"Job {job_id}: Detecting bottlenecks...")
        bottlenecks = detect_bottlenecks(congestion_segments, road_network)
        jobs[job_id].bottlenecks = bottlenecks
        logger.info(f"Job {job_id}: Found {len(bottlenecks)} bottlenecks")

        # Step 4: Generate recommendations
        logger.info(f"Job {job_id}: Generating recommendations...")
        solutions = generate_recommendations(bottlenecks, congestion_segments, road_network)
        jobs[job_id].solutions = solutions
        logger.info(f"Job {job_id}: Generated {len(solutions)} solutions")

        # Mark as completed
        jobs[job_id].status = AnalysisStatus.completed
        logger.info(f"Job {job_id}: Analysis completed successfully")

    except Exception as e:
        logger.error(f"Job {job_id}: Analysis failed: {e}", exc_info=True)
        jobs[job_id].status = AnalysisStatus.failed
        jobs[job_id].error = str(e)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )