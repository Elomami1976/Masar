"""Congestion measurement module.

Computes congestion index per road segment using traffic provider data
and identifies peak hours automatically.
"""

from typing import Optional
import numpy as np

from app.traffic import TrafficProvider
from app.models import CongestionSegment


async def measure_congestion(
    road_network_geojson: dict,
    traffic_provider: TrafficProvider,
) -> tuple[list[CongestionSegment], int, int]:
    """Measure congestion for all road segments.

    Fetches typical speeds for each hour of a weekday, identifies peak hours,
    and computes congestion indices.

    Returns:
        - List of CongestionSegment objects
        - Morning peak hour (0-23)
        - Evening peak hour (0-23)
    """
    features = road_network_geojson.get("features", [])
    if not features:
        return [], 7, 17

    # Get speeds for all 24 hours on a weekday (Monday = 0)
    hourly_speeds: list[dict[int, float]] = []
    for hour in range(24):
        speeds = await traffic_provider.get_segment_speeds(
            road_network_geojson, hour, day_of_week=0
        )
        hourly_speeds.append(speeds)

    # Identify peak hours: hours with lowest average speed
    avg_speeds = []
    for hour in range(24):
        seg_speeds = list(hourly_speeds[hour].values())
        if seg_speeds:
            avg_speeds.append(np.mean(seg_speeds))
        else:
            avg_speeds.append(0)

    # Find morning peak (6-10) and evening peak (16-20)
    morning_slice = avg_speeds[6:11]  # hours 6-10
    evening_slice = avg_speeds[16:21]  # hours 16-20

    morning_peak = 6 + (morning_slice.index(min(morning_slice)) if morning_slice else 2)
    evening_peak = 16 + (evening_slice.index(min(evening_slice)) if evening_slice else 3)

    # Use the more congested peak for the congestion index
    peak_hour = morning_peak if avg_speeds[morning_peak] <= avg_speeds[evening_peak] else evening_peak
    peak_speeds = hourly_speeds[peak_hour]

    segments = []
    for idx, feat in enumerate(features):
        props = feat.get("properties", {})
        free_flow = props.get("free_flow_speed", 50)
        typical_speed = peak_speeds.get(idx, free_flow)

        if free_flow > 0:
            congestion_index = round(1 - (typical_speed / free_flow), 4)
        else:
            congestion_index = 0.0

        # Clamp to [0, 1]
        congestion_index = max(0.0, min(1.0, congestion_index))

        segment = CongestionSegment(
            geometry=feat.get("geometry"),
            road_name=props.get("name"),
            road_class=props.get("highway", "unclassified"),
            free_flow_speed=free_flow,
            typical_speed=round(typical_speed, 1),
            congestion_index=congestion_index,
            lane_count=props.get("lanes"),
        )
        segments.append(segment)

    return segments, morning_peak, evening_peak