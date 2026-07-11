"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Mock mode — when True, no external API keys needed
    masar_mock: bool = True

    # Traffic API keys (optional when mock=True)
    tomtom_api_key: Optional[str] = None
    here_api_key: Optional[str] = None

    # Satellite API keys (optional, Phase 2)
    sentinelhub_client_id: Optional[str] = None
    sentinelhub_client_secret: Optional[str] = None

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:3000"

    # Rate limiting
    rate_limit_per_minute: int = 10

    # Cache
    cache_dir: str = "./.cache"

    # Polygon area cap in km²
    max_area_km2: float = 25.0

    # Nominatim
    nominatim_user_agent: str = "Masar/1.0 (traffic-analysis-app)"

    # SUMO path (optional, Phase 2)
    sumo_home: Optional[str] = None

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()