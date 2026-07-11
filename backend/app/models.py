"""Pydantic models / schemas for the Masar API."""

from pydantic import BaseModel, Field
from typing import Optional, Any
from enum import Enum


class SolutionType(str, Enum):
    road_widening = "road_widening"
    overpass_bridge = "overpass_bridge"
    tunnel = "tunnel"
    smart_signals = "smart_signals"
    one_way_conversion = "one_way_conversion"
    roundabout_redesign = "roundabout_redesign"
    new_parallel_route = "new_parallel_route"
    bus_lane = "bus_lane"


class Solution(BaseModel):
    type: SolutionType
    geometry: Any  # GeoJSON geometry dict
    cost_range_low: float  # in USD
    cost_range_high: float
    improvement_pct: float  # projected % travel time improvement
    description_ar: str
    description_en: str
    score: float  # impact / cost ranking score


class CongestionSegment(BaseModel):
    """A road segment with its congestion data."""
    geometry: Any  # GeoJSON LineString
    road_name: Optional[str] = None
    road_class: str
    free_flow_speed: float  # km/h
    typical_speed: float  # km/h
    congestion_index: float  # 0 = free flow, 1 = fully congested
    lane_count: Optional[int] = None


class Bottleneck(BaseModel):
    """A detected bottleneck location."""
    geometry: Any  # GeoJSON Point or LineString
    congestion_index: float
    centrality: float
    score: float  # combined bottleneck score
    road_name: Optional[str] = None


class AnalysisRequest(BaseModel):
    polygon: Any  # GeoJSON Polygon or MultiPolygon
    city: str


class AnalysisStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class AnalysisResult(BaseModel):
    job_id: str
    status: AnalysisStatus
    congestion_segments: list[CongestionSegment] = []
    bottlenecks: list[Bottleneck] = []
    solutions: list[Solution] = []
    error: Optional[str] = None


class GeocodeResult(BaseModel):
    lat: float
    lng: float
    display_name: str
    bounding_box: Optional[list[float]] = None  # [min_lat, max_lat, min_lng, max_lng]