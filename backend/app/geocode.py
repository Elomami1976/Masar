"""Geocoding service using Nominatim (OSM, free, supports Arabic)."""

import httpx
import asyncio
from typing import Optional

from app.config import settings
from app.models import GeocodeResult


async def geocode_city(query: str) -> Optional[GeocodeResult]:
    """Geocode a city name using Nominatim.

    Supports Arabic and English city names.
    Returns the first matching result or None.
    """
    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": query,
        "format": "json",
        "limit": 1,
        "addressdetails": 1,
        "polygon_geojson": 0,
    }

    headers = {
        "User-Agent": settings.nominatim_user_agent,
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, httpx.TimeoutException) as e:
            # Fallback: try again with a simpler query
            try:
                response = await client.get(
                    url,
                    params={"q": query, "format": "json", "limit": 1},
                    headers=headers,
                    timeout=10,
                )
                response.raise_for_status()
                data = response.json()
            except Exception:
                return None

    if not data:
        return None

    result = data[0]
    lat = float(result.get("lat", 0))
    lng = float(result.get("lon", 0))
    display_name = result.get("display_name", query)

    # Parse bounding box if available
    bbox = result.get("boundingbox")
    bounding_box = None
    if bbox and len(bbox) == 4:
        bounding_box = [float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])]

    return GeocodeResult(
        lat=lat,
        lng=lng,
        display_name=display_name,
        bounding_box=bounding_box,
    )