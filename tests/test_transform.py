"""Unit tests for PySpark / Silver transformation logic."""

import pandas as pd
from src.transform.pyspark_silver import normalize_bronze_record, clean_and_validate_silver_df


def test_normalize_bronze_record_unpacks_arrays():
    mock_bronze = {
        "metadata": {
            "city_id": 1,
            "city_name": "Nagpur",
            "state": "Maharashtra",
            "region": "Central",
            "latitude": 21.1458,
            "longitude": 79.0882,
        },
        "air_quality": {
            "hourly": {
                "time": ["2026-11-27T00:00", "2026-11-27T01:00"],
                "pm2_5": [30.5, 42.0],
                "pm10": [60.0, 75.0],
                "us_aqi": [85, 115],
            }
        },
        "weather": {
            "hourly": {
                "time": ["2026-11-27T00:00", "2026-11-27T01:00"],
                "temperature_2m": [24.0, 23.5],
                "relative_humidity_2m": [55.0, 58.0],
                "wind_speed_10m": [12.0, 10.5],
            }
        },
    }

    records = normalize_bronze_record(mock_bronze)
    assert len(records) == 2
    assert records[0]["city_name"] == "Nagpur"
    assert records[0]["pm2_5"] == 30.5
    assert records[1]["temperature_2m"] == 23.5


def test_clean_and_validate_silver_df_cleans_and_deduplicates():
    raw_data = [
        {
            "city_id": 1,
            "city_name": "Delhi",
            "state": "Delhi",
            "region": "North",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timestamp_str": "2026-11-27T00:00",
            "us_aqi": -5,  # Invalid: negative AQI
            "relative_humidity_2m": 120.0,  # Invalid: > 100%
            "wind_speed_10m": -2.0,  # Invalid: negative wind
            "pm2_5": 85.0,
        },
        {
            "city_id": 1,
            "city_name": "Delhi",
            "state": "Delhi",
            "region": "North",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timestamp_str": "2026-11-27T00:00",  # Duplicate timestamp for same city
            "us_aqi": 210,
            "relative_humidity_2m": 65.0,
            "wind_speed_10m": 5.0,
            "pm2_5": 85.0,
        },
    ]
    df = pd.DataFrame(raw_data)
    clean_df = clean_and_validate_silver_df(df)

    # 1. Deduplication: must only have 1 row left
    assert len(clean_df) == 1

    # 2. Duplicate kept should be the last valid one
    row = clean_df.iloc[0]
    assert row["us_aqi"] == 210
    assert 0 <= row["relative_humidity_2m"] <= 100
    assert row["wind_speed_10m"] >= 0

    # 3. Timestamps: both UTC and IST computed
    assert "timestamp_utc" in clean_df.columns
    assert "timestamp_ist" in clean_df.columns
    assert "date" in clean_df.columns
    assert "hour" in clean_df.columns
