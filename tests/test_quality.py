"""Unit tests for Great Expectations validation checkpoint."""

from unittest.mock import patch
import pandas as pd
import pytest
from src.quality.ge_checkpoint import run_data_quality_checks


def test_quality_checkpoint_passes_valid_data():
    valid_data = [
        {
            "city_name": "Nagpur",
            "timestamp_utc": pd.Timestamp("2026-11-27 10:00:00"),
            "date": pd.Timestamp("2026-11-27").date(),
            "us_aqi": 85,
            "relative_humidity_2m": 50.0,
            "temperature_2m": 26.5,
            "pm2_5": 28.0,
            "pm10": 60.0,
            "wind_speed_10m": 8.0,
        },
        {
            "city_name": "Delhi",
            "timestamp_utc": pd.Timestamp("2026-11-27 10:00:00"),
            "date": pd.Timestamp("2026-11-27").date(),
            "us_aqi": 210,
            "relative_humidity_2m": 60.0,
            "temperature_2m": 18.0,
            "pm2_5": 110.0,
            "pm10": 190.0,
            "wind_speed_10m": 4.0,
        },
    ]
    df = pd.DataFrame(valid_data)

    with patch("src.quality.ge_checkpoint.get_db_engine"):
        res = run_data_quality_checks(df=df)
        assert res["success"] is True
        assert res["failures_count"] == 0


def test_quality_checkpoint_fails_on_unauthorized_city():
    invalid_data = [
        {
            "city_name": "London",  # Not in 20 Indian cities!
            "timestamp_utc": pd.Timestamp("2026-11-27 10:00:00"),
            "date": pd.Timestamp("2026-11-27").date(),
            "us_aqi": 50,
            "relative_humidity_2m": 50.0,
            "temperature_2m": 15.0,
            "pm2_5": 12.0,
            "pm10": 20.0,
        }
    ]
    df = pd.DataFrame(invalid_data)

    with patch("src.quality.ge_checkpoint.send_telegram_alert"):
        with patch("src.quality.ge_checkpoint.get_db_engine"):
            with pytest.raises(ValueError):
                run_data_quality_checks(df=df)
