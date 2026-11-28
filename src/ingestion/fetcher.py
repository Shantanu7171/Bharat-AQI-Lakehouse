"""Ingestion fetcher that orchestrates API calls and writes to MinIO Bronze layer."""

import datetime
from typing import Any, Dict, Optional

from src.ingestion.open_meteo_client import OpenMeteoClient
from src.utils.config_loader import CityConfig
from src.utils.logger import logger
from src.utils.s3_client import upload_json_to_s3


def fetch_city_data_to_bronze(
    city: CityConfig,
    client: Optional[OpenMeteoClient] = None,
    past_days: Optional[int] = 2,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    is_historical_archive: bool = False,
) -> Dict[str, Any]:
    """
    Fetch both Air Quality and Weather data for a single city,
    structure the raw payload with lineage metadata, and save to Bronze in MinIO.
    Partition format: bronze/year=YYYY/month=MM/day=DD/hour=HH/{city_name}.json
    """
    api_client = client or OpenMeteoClient()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    ingestion_time_str = now_utc.isoformat()

    logger.info(f"Ingesting raw data for city: {city.name} ({city.state})")

    # 1. Fetch Air Quality
    aq_data = api_client.fetch_air_quality(
        latitude=city.latitude,
        longitude=city.longitude,
        past_days=past_days,
        start_date=start_date,
        end_date=end_date,
    )

    # 2. Fetch Weather
    weather_data = api_client.fetch_weather(
        latitude=city.latitude,
        longitude=city.longitude,
        past_days=past_days,
        start_date=start_date,
        end_date=end_date,
        is_historical_archive=is_historical_archive,
    )

    # Combine into Bronze raw payload with metadata
    bronze_payload = {
        "metadata": {
            "city_id": city.id,
            "city_name": city.name,
            "state": city.state,
            "region": city.region,
            "latitude": city.latitude,
            "longitude": city.longitude,
            "timezone": city.timezone,
            "ingested_at_utc": ingestion_time_str,
            "pipeline_version": "1.0.0",
            "is_backfill": bool(start_date and end_date),
        },
        "air_quality": aq_data,
        "weather": weather_data,
    }

    # Construct partitioned Bronze key: bronze/year=YYYY/month=MM/day=DD/hour=HH/city={city_name}.json
    s3_key = (
        f"bronze/year={now_utc.strftime('%Y')}/month={now_utc.strftime('%m')}/"
        f"day={now_utc.strftime('%d')}/hour={now_utc.strftime('%H')}/city={city.name}.json"
    )

    s3_uri = upload_json_to_s3(bronze_payload, s3_key)
    logger.info(f"Successfully stored raw Bronze payload for {city.name} at {s3_uri}")

    return {
        "city_name": city.name,
        "s3_key": s3_key,
        "s3_uri": s3_uri,
        "hourly_records_count": len(aq_data.get("hourly", {}).get("time", [])),
        "status": "SUCCESS",
    }
