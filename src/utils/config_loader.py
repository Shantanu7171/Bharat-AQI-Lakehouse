"""Configuration loader for cities and lakehouse environment."""

import os
from pathlib import Path
from typing import Any, Dict, List
from pydantic import BaseModel, Field
import yaml

from src.utils.logger import logger


class CityConfig(BaseModel):
    """Pydantic model for city configuration."""

    id: int
    name: str
    state: str
    latitude: float
    longitude: float
    region: str
    timezone: str = "Asia/Kolkata"


class LakehouseConfig(BaseModel):
    """Global configuration settings for the Lakehouse."""

    environment: str = Field(default="local")
    minio_endpoint: str = Field(default="http://minio:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin")
    minio_bucket: str = Field(default="bharat-aqi-lakehouse")
    postgres_host: str = Field(default="postgres")
    postgres_port: int = Field(default=5432)
    postgres_user: str = Field(default="postgres")
    postgres_password: str = Field(default="postgres")
    postgres_db: str = Field(default="warehouse")
    telegram_bot_token: str = Field(default="mock_telegram_token")
    telegram_chat_id: str = Field(default="mock_chat_id")
    telegram_aqi_threshold: int = Field(default=200)
    telegram_cooldown_hours: int = Field(default=6)


def get_project_root() -> Path:
    """Return the root path of the project."""
    # Checks current directory or parent directory where config/ exists
    candidates = [
        Path(os.getcwd()),
        Path("/opt/airflow"),
        Path("/app"),
        Path(__file__).resolve().parent.parent.parent,
    ]
    for c in candidates:
        if (c / "config" / "cities.yaml").exists():
            return c
    return Path(os.getcwd())


def load_cities_config(config_path: str = "config/cities.yaml") -> List[CityConfig]:
    """Load and validate the list of 20 Indian cities from YAML."""
    root = get_project_root()
    full_path = root / config_path if not os.path.isabs(config_path) else Path(config_path)

    if not full_path.exists():
        logger.error(f"Cities configuration file not found at: {full_path}")
        raise FileNotFoundError(f"Missing {full_path}")

    with open(full_path, "r", encoding="utf-8") as f:
        data: Dict[str, Any] = yaml.safe_load(f)

    raw_cities = data.get("cities", [])
    cities = [CityConfig(**c) for c in raw_cities]
    logger.info(f"Loaded {len(cities)} cities successfully from {full_path}")
    return cities


def load_lakehouse_config() -> LakehouseConfig:
    """Load lakehouse configuration from environment variables."""
    return LakehouseConfig(
        environment=os.getenv("ENVIRONMENT", "local"),
        minio_endpoint=os.getenv("MINIO_ENDPOINT", "http://minio:9000"),
        minio_access_key=os.getenv("AWS_ACCESS_KEY_ID", os.getenv("MINIO_ROOT_USER", "minioadmin")),
        minio_secret_key=os.getenv("AWS_SECRET_ACCESS_KEY", os.getenv("MINIO_ROOT_PASSWORD", "minioadmin")),
        minio_bucket=os.getenv("MINIO_BUCKET_NAME", "bharat-aqi-lakehouse"),
        postgres_host=os.getenv("POSTGRES_HOST", "postgres"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        postgres_user=os.getenv("POSTGRES_USER", "postgres"),
        postgres_password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        postgres_db=os.getenv("WAREHOUSE_DB", "warehouse"),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "mock_telegram_token"),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "mock_chat_id"),
        telegram_aqi_threshold=int(os.getenv("TELEGRAM_ALERT_THRESHOLD_AQI", "200")),
        telegram_cooldown_hours=int(os.getenv("TELEGRAM_ALERT_COOLDOWN_HOURS", "6")),
    )
