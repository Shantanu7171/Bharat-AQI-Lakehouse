"""Unit tests for Open-Meteo ingestion with mocked API responses."""

from unittest.mock import MagicMock, patch
from src.ingestion.open_meteo_client import OpenMeteoClient
from src.ingestion.fetcher import fetch_city_data_to_bronze
from src.utils.config_loader import CityConfig


def test_open_meteo_client_aq_success():
    client = OpenMeteoClient()
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "hourly": {
            "time": ["2026-11-27T00:00", "2026-11-27T01:00"],
            "pm2_5": [45.2, 52.1],
            "pm10": [88.0, 95.5],
            "us_aqi": [124, 142],
        }
    }
    mock_resp.raise_for_status = MagicMock()

    with patch.object(client.session, "get", return_value=mock_resp) as mock_get:
        data = client.fetch_air_quality(latitude=21.1458, longitude=79.0882)
        assert "hourly" in data
        assert len(data["hourly"]["time"]) == 2
        mock_get.assert_called_once()


def test_fetch_city_data_to_bronze_creates_valid_payload():
    city = CityConfig(
        id=1,
        name="Nagpur",
        state="Maharashtra",
        latitude=21.1458,
        longitude=79.0882,
        region="Central",
    )
    mock_client = MagicMock()
    mock_client.fetch_air_quality.return_value = {
        "hourly": {"time": ["2026-11-27T00:00"], "pm2_5": [35.0], "us_aqi": [99]}
    }
    mock_client.fetch_weather.return_value = {
        "hourly": {"time": ["2026-11-27T00:00"], "temperature_2m": [22.5], "relative_humidity_2m": [60]}
    }

    with patch("src.ingestion.fetcher.upload_json_to_s3", return_value="s3://test-bucket/test.json"):
        res = fetch_city_data_to_bronze(city=city, client=mock_client)
        assert res["city_name"] == "Nagpur"
        assert res["status"] == "SUCCESS"
        assert res["hourly_records_count"] == 1
        assert "s3_key" in res
