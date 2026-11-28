"""Unit tests for Telegram alerts and cooldown suppression logic."""

from unittest.mock import patch
import pandas as pd
from src.alerts.telegram_bot import get_aqi_category_and_tip, check_and_send_aqi_alerts


def test_aqi_category_mapping():
    assert get_aqi_category_and_tip(45)["category"] == "Good"
    assert get_aqi_category_and_tip(85)["category"] == "Satisfactory"
    assert get_aqi_category_and_tip(150)["category"] == "Moderate"
    assert get_aqi_category_and_tip(250)["category"] == "Poor"
    assert get_aqi_category_and_tip(350)["category"] == "Very Poor"
    assert get_aqi_category_and_tip(450)["category"] == "Severe"


def test_alerts_dispatched_for_aqi_above_200():
    df = pd.DataFrame(
        [
            {
                "city_name": "Nagpur",
                "timestamp_utc": pd.Timestamp("2026-11-27 10:00:00"),
                "us_aqi": 80,  # Below threshold
                "pm2_5": 25.0,
                "pm10": 55.0,
            },
            {
                "city_name": "Delhi",
                "timestamp_utc": pd.Timestamp("2026-11-27 10:00:00"),
                "us_aqi": 280,  # Above 200 threshold!
                "pm2_5": 140.0,
                "pm10": 250.0,
            },
        ]
    )

    with patch("src.alerts.telegram_bot.is_city_in_cooldown", return_value=False):
        with patch("src.alerts.telegram_bot.record_city_alert") as mock_record:
            with patch("src.alerts.telegram_bot.send_telegram_alert", return_value=True):
                count = check_and_send_aqi_alerts(df, threshold=200)
                assert count == 1
                mock_record.assert_called_once()


def test_alerts_suppressed_when_in_cooldown():
    df = pd.DataFrame(
        [
            {
                "city_name": "Delhi",
                "timestamp_utc": pd.Timestamp("2026-11-27 10:00:00"),
                "us_aqi": 280,
                "pm2_5": 140.0,
                "pm10": 250.0,
            }
        ]
    )

    with patch("src.alerts.telegram_bot.is_city_in_cooldown", return_value=True):
        count = check_and_send_aqi_alerts(df, threshold=200)
        # Suppressed due to cooldown
        assert count == 0
