"""Traffic data provider interface and implementations.

All providers implement the TrafficProvider ABC so the app can
switch between TomTom, HERE, or Mock seamlessly.
"""

from abc import ABC, abstractmethod
from typing import Optional
import random
import math
import hashlib
import json

from app.config import settings


class TrafficProvider(ABC):
    """Abstract interface for traffic data providers."""

    @abstractmethod
    async def get_segment_speeds(
        self,
        road_geojson: dict,
        hour: int,
        day_of_week: int,
    ) -> dict[int, float]:
        """Return a dict mapping segment index -> typical speed (km/h)."""
        ...


class MockProvider(TrafficProvider):
    """Generates realistic synthetic traffic data for development and demos.

    Produces a weekly congestion pattern:
    - Peak hours: 7-9 AM and 5-7 PM weekdays → higher congestion
    - Off-peak: lower congestion
    - Weekends: moderate congestion
    - Higher-class roads (motorway) get more congestion than residential
    """

    def __init__(self, seed: int = 42):
        self._rng = random.Random(seed)

    async def get_segment_speeds(
        self,
        road_geojson: dict,
        hour: int,
        day_of_week: int,
    ) -> dict[int, float]:
        features = road_geojson.get("features", [])
        result: dict[int, float] = {}

        for idx, feat in enumerate(features):
            props = feat.get("properties", {})
            road_class = props.get("highway", "residential")
            free_flow = self._get_free_flow_speed(road_class)
            congestion_factor = self._congestion_factor(
                road_class, hour, day_of_week, idx
            )
            typical_speed = free_flow * (1 - congestion_factor)
            result[idx] = round(typical_speed, 1)

        return result

    def _get_free_flow_speed(self, road_class: str) -> float:
        """Free-flow speed in km/h by road class."""
        speeds = {
            "motorway": 120,
            "trunk": 100,
            "primary": 80,
            "secondary": 60,
            "tertiary": 50,
            "residential": 40,
            "living_street": 20,
            "unclassified": 50,
        }
        return speeds.get(road_class, 50)

    def _congestion_factor(
        self, road_class: str, hour: int, day_of_week: int, seed_offset: int
    ) -> float:
        """Compute a congestion factor between 0 and ~0.9."""
        is_weekend = day_of_week >= 5

        # Base congestion by road class
        class_base = {
            "motorway": 0.3,
            "trunk": 0.25,
            "primary": 0.2,
            "secondary": 0.15,
            "tertiary": 0.1,
            "residential": 0.05,
        }.get(road_class, 0.1)

        # Time-of-day multiplier
        if is_weekend:
            if 10 <= hour <= 14:
                time_mult = 1.5
            elif 17 <= hour <= 20:
                time_mult = 1.3
            else:
                time_mult = 0.6
        else:
            # Weekday: morning peak 7-9, evening peak 17-19
            if 7 <= hour <= 9:
                time_mult = 2.5
            elif 17 <= hour <= 19:
                time_mult = 2.8
            elif 12 <= hour <= 14:
                time_mult = 1.5
            elif 20 <= hour <= 22:
                time_mult = 1.2
            else:
                time_mult = 0.4

        # Add some per-segment randomness for realism
        self._rng = random.Random(seed_offset + hour + day_of_week)
        noise = self._rng.uniform(-0.1, 0.15)

        factor = class_base * time_mult + noise
        return max(0.0, min(0.9, factor))


class TomTomProvider(TrafficProvider):
    """TomTom Traffic API provider (real-time + historical)."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def get_segment_speeds(
        self,
        road_geojson: dict,
        hour: int,
        day_of_week: int,
    ) -> dict[int, float]:
        # TODO: Implement TomTom API integration
        # For now, fall back to mock
        mock = MockProvider()
        return await mock.get_segment_speeds(road_geojson, hour, day_of_week)


class HereProvider(TrafficProvider):
    """HERE Traffic API provider."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def get_segment_speeds(
        self,
        road_geojson: dict,
        hour: int,
        day_of_week: int,
    ) -> dict[int, float]:
        # TODO: Implement HERE API integration
        mock = MockProvider()
        return await mock.get_segment_speeds(road_geojson, hour, day_of_week)


def get_traffic_provider() -> TrafficProvider:
    """Factory: returns the appropriate provider based on config."""
    if settings.masar_mock:
        return MockProvider()
    if settings.tomtom_api_key:
        return TomTomProvider(settings.tomtom_api_key)
    if settings.here_api_key:
        return HereProvider(settings.here_api_key)
    return MockProvider()