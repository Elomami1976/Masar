"""Road network extraction using osmnx.

Pulls the road network inside a user-drawn polygon and computes
theoretical capacity per segment.
"""

import osmnx as ox
import geopandas as gpd
import networkx as nx
from shapely.geometry import shape, Polygon, MultiPolygon
from typing import Optional
import hashlib
import json

from app.config import settings


def _polygon_hash(polygon_geojson: dict) -> str:
    """Create a hash of the polygon for caching."""
    raw = json.dumps(polygon_geojson, sort_keys=True)
    return hashlib.md5(raw.encode()).hexdigest()


def extract_road_network(polygon_geojson: dict) -> dict:
    """Extract the road network inside a polygon.

    Returns a GeoJSON FeatureCollection of road segments with properties:
    - highway: road class
    - lanes: lane count (if available)
    - name: road name
    - length: segment length in meters
    - free_flow_speed: estimated free-flow speed in km/h
    - theoretical_capacity: vehicles per hour per lane estimate
    """
    polygon = shape(polygon_geojson)

    # Ensure polygon is in EPSG:4326
    if not polygon.is_valid:
        polygon = polygon.buffer(0)

    # Download the road network
    try:
        G = ox.graph_from_polygon(
            polygon,
            network_type="drive",
            simplify=True,
            retain_all=True,
            truncate_by_edge=True,
        )
    except Exception as e:
        raise RuntimeError(f"Failed to extract road network: {e}")

    # Convert graph to GeoJSON
    edges = ox.graph_to_gdfs(G, nodes=False, edges=True)

    if edges.empty:
        return {"type": "FeatureCollection", "features": []}

    # Build features
    features = []
    for _, row in edges.iterrows():
        geom = row.geometry
        if geom is None:
            continue

        highway = row.get("highway", "unclassified")
        if isinstance(highway, list):
            highway = highway[0] if highway else "unclassified"

        lanes = row.get("lanes", None)
        if lanes is not None:
            try:
                lanes = int(float(lanes))
            except (ValueError, TypeError):
                lanes = None

        name = row.get("name", None)
        if isinstance(name, list):
            name = name[0] if name else None

        length = row.get("length", 0)
        if length is None:
            length = 0

        free_flow_speed = _free_flow_speed(highway)
        theoretical_capacity = _theoretical_capacity(highway, lanes)

        feature = {
            "type": "Feature",
            "geometry": geom.__geo_interface__,
            "properties": {
                "highway": highway,
                "lanes": lanes,
                "name": name,
                "length": length,
                "free_flow_speed": free_flow_speed,
                "theoretical_capacity": theoretical_capacity,
            },
        }
        features.append(feature)

    return {"type": "FeatureCollection", "features": features}


def _free_flow_speed(highway: str) -> float:
    """Estimate free-flow speed in km/h from road class."""
    speeds = {
        "motorway": 120,
        "motorway_link": 80,
        "trunk": 100,
        "trunk_link": 70,
        "primary": 80,
        "primary_link": 60,
        "secondary": 60,
        "secondary_link": 50,
        "tertiary": 50,
        "tertiary_link": 40,
        "residential": 40,
        "living_street": 20,
        "service": 30,
        "unclassified": 50,
    }
    return speeds.get(highway, 50)


def _theoretical_capacity(highway: str, lanes: Optional[int]) -> int:
    """Estimate theoretical capacity in vehicles per hour.

    Based on Highway Capacity Manual approximate values per lane:
    - Motorway: 2200 veh/h/lane
    - Arterial: 1800 veh/h/lane
    - Collector: 1500 veh/h/lane
    - Local: 1000 veh/h/lane
    """
    per_lane = {
        "motorway": 2200,
        "motorway_link": 1800,
        "trunk": 2000,
        "trunk_link": 1600,
        "primary": 1800,
        "primary_link": 1500,
        "secondary": 1500,
        "secondary_link": 1200,
        "tertiary": 1200,
        "tertiary_link": 1000,
        "residential": 800,
        "living_street": 500,
        "service": 600,
        "unclassified": 1000,
    }
    base = per_lane.get(highway, 1000)
    lane_count = lanes if lanes and lanes > 0 else 1
    return base * lane_count