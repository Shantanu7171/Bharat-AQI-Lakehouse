"""Open-Meteo Air Quality and Weather API Client with Retries & Rate Limiting."""

import datetime
from typing import Any, Dict, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential_jitter

from src.utils.logger import logger


class OpenMeteoClient:
    """Resilient client for Open-Meteo Air Quality and Weather APIs."""

    AQ_BASE_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
    WEATHER_BASE_URL = "https://api.open-meteo.com/v1/forecast"
    ARCHIVE_BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.session = requests.Session()
        # Configure pooling and underlying TCP retries
        retries = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retries, pool_connections=20, pool_maxsize=20)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self.session.headers.update({"User-Agent": "BharatAQILakehouse/1.0 (AirQualityPipeline)"})

    @retry(
        retry=retry_if_exception_type((requests.RequestException, TimeoutError)),
        stop=stop_after_attempt(5),
        wait=wait_exponential_jitter(initial=1, max=30, jitter=1),
        reraise=True,
    )
    def fetch_air_quality(
        self,
        latitude: float,
        longitude: float,
        past_days: Optional[int] = 2,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Fetch hourly air quality metrics for given coordinates."""
        params: Dict[str, Any] = {
            "latitude": round(latitude, 4),
            "longitude": round(longitude, 4),
            "hourly": "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,us_aqi,european_aqi",
            "timezone": "UTC",
        }
        if start_date and end_date:
            params["start_date"] = start_date
            params["end_date"] = end_date
        elif past_days:
            params["past_days"] = past_days
            params["forecast_days"] = 1

        logger.debug(f"Calling Open-Meteo AQ API at ({latitude}, {longitude})")
        resp = self.session.get(self.AQ_BASE_URL, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    @retry(
        retry=retry_if_exception_type((requests.RequestException, TimeoutError)),
        stop=stop_after_attempt(5),
        wait=wait_exponential_jitter(initial=1, max=30, jitter=1),
        reraise=True,
    )
    def fetch_weather(
        self,
        latitude: float,
        longitude: float,
        past_days: Optional[int] = 2,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        is_historical_archive: bool = False,
    ) -> Dict[str, Any]:
        """Fetch hourly weather metrics for given coordinates."""
        params: Dict[str, Any] = {
            "latitude": round(latitude, 4),
            "longitude": round(longitude, 4),
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
            "timezone": "UTC",
        }
        base_url = self.WEATHER_BASE_URL
        if start_date and end_date:
            params["start_date"] = start_date
            params["end_date"] = end_date
            if is_historical_archive:
                base_url = self.ARCHIVE_BASE_URL
        elif past_days:
            params["past_days"] = past_days
            params["forecast_days"] = 1

        logger.debug(f"Calling Open-Meteo Weather API at ({latitude}, {longitude})")
        resp = self.session.get(base_url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()
