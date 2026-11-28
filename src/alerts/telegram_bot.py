"""
Telegram Alerting Engine for Bharat AQI Lakehouse.
Sends proactive warnings for hazardous AQI levels (>200) and pipeline failure alerts.
Enforces a 6-hour cooldown window per city to prevent notification fatigue.
"""

import datetime
from typing import Any, Dict
import pandas as pd
import requests
from sqlalchemy import text

from src.utils.logger import logger
from src.utils.config_loader import load_lakehouse_config
from src.utils.db_client import get_db_engine


def get_aqi_category_and_tip(aqi: int) -> Dict[str, str]:
    """Map AQI value to Central Pollution Control Board (CPCB) India category and health tip."""
    if aqi <= 50:
        return {
            "category": "Good",
            "tip": "Air quality is satisfactory and poses little or no risk. Great time for outdoors!",
        }
    elif aqi <= 100:
        return {"category": "Satisfactory", "tip": "Minor breathing discomfort to sensitive people."}
    elif aqi <= 200:
        return {
            "category": "Moderate",
            "tip": "Breathing discomfort to people with lung disease, children, and elderly.",
        }
    elif aqi <= 300:
        return {
            "category": "Poor",
            "tip": "Breathing discomfort to most people on prolonged exposure. Wear N95 mask outside.",
        }
    elif aqi <= 400:
        return {
            "category": "Very Poor",
            "tip": "Respiratory illness on prolonged exposure. Avoid morning/evening walks, use air purifiers.",
        }
    else:
        return {
            "category": "Severe",
            "tip": "Affects healthy people and seriously impacts those with existing ailments. Stay strictly indoors!",
        }


def send_telegram_alert(message: str) -> bool:
    """Send a formatted HTML message via Telegram Bot API."""
    cfg = load_lakehouse_config()
    token = cfg.telegram_bot_token
    chat_id = cfg.telegram_chat_id

    # If mock token or empty, gracefully log and return
    if not token or token == "mock_telegram_token" or not chat_id or chat_id == "mock_chat_id":
        logger.info(f"[TELEGRAM MOCK ALERT] {message.replace('<br>', ' ').replace('<b>', '').replace('</b>', '')}")
        return True

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            logger.info("Telegram alert dispatched successfully.")
            return True
        else:
            logger.warning(f"Telegram API responded with status {resp.status_code}: {resp.text}")
            return False
    except Exception as e:
        logger.error(f"Failed to deliver Telegram alert: {e}")
        return False


def is_city_in_cooldown(city_name: str, cooldown_hours: int = 6) -> bool:
    """Check if the city has already been alerted within the cooldown period."""
    try:
        engine = get_db_engine()
        with engine.connect() as conn:
            query = text("""
                SELECT alert_timestamp 
                FROM quality.alert_history 
                WHERE city_name = :city 
                ORDER BY alert_timestamp DESC 
                LIMIT 1;
            """)
            result = conn.execute(query, {"city": city_name}).fetchone()
            if result and result[0]:
                last_alert_time = result[0]
                now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
                if (now - last_alert_time).total_seconds() < cooldown_hours * 3600:
                    return True
    except Exception as e:
        logger.debug(f"Could not query alert history from DB (table might not exist yet): {e}")
    return False


def record_city_alert(city_name: str, aqi: int, category: str) -> None:
    """Record that an alert was triggered for this city to enforce cooldown."""
    try:
        engine = get_db_engine()
        with engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO quality.alert_history (city_name, aqi, category, alert_timestamp)
                    VALUES (:city, :aqi, :cat, CURRENT_TIMESTAMP);
                """),
                {"city": city_name, "aqi": aqi, "cat": category},
            )
    except Exception as e:
        logger.warning(f"Could not record city alert to DB: {e}")


def check_and_send_aqi_alerts(df: pd.DataFrame, threshold: int = 200) -> int:
    """
    Scan the latest records in the DataFrame for cities crossing the AQI threshold.
    Sends alerts for qualifying cities that are not in cooldown.
    """
    if df.empty or "us_aqi" not in df.columns or "city_name" not in df.columns:
        return 0

    cfg = load_lakehouse_config()
    limit = threshold or cfg.telegram_aqi_threshold
    cooldown = cfg.telegram_cooldown_hours

    # Take the latest row per city
    latest_per_city = df.sort_values(by="timestamp_utc").groupby("city_name").last().reset_index()
    hazardous = latest_per_city[latest_per_city["us_aqi"] >= limit]

    alerts_sent = 0
    for _, row in hazardous.iterrows():
        city = row["city_name"]
        aqi_val = int(row["us_aqi"])
        pm2_5_val = round(float(row.get("pm2_5", 0) or 0), 1)
        pm10_val = round(float(row.get("pm10", 0) or 0), 1)

        if is_city_in_cooldown(city, cooldown_hours=cooldown):
            logger.info(
                f"City '{city}' crossed AQI threshold ({aqi_val}) but is within {cooldown}h cooldown. Suppressing alert."
            )
            continue

        info = get_aqi_category_and_tip(aqi_val)
        cat = info["category"]
        tip = info["tip"]

        msg = (
            f"🌫️ <b>Bharat AQI Hazardous Alert: {city}</b>\n"
            f"• <b>AQI:</b> {aqi_val} ({cat})\n"
            f"• <b>PM2.5:</b> {pm2_5_val} µg/m³ | <b>PM10:</b> {pm10_val} µg/m³\n"
            f"• <b>Health Advisory:</b> {tip}\n"
            f"• <i>Reported at {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} IST</i>"
        )

        success = send_telegram_alert(msg)
        if success:
            record_city_alert(city, aqi_val, cat)
            alerts_sent += 1

    return alerts_sent


def airflow_dag_failure_alert(context: Dict[str, Any]) -> None:
    """Airflow failure callback to send failure notifications to Telegram."""
    dag_id = context.get("dag", {}).dag_id if hasattr(context.get("dag"), "dag_id") else "Unknown DAG"
    task_id = (
        context.get("task_instance", {}).task_id if hasattr(context.get("task_instance"), "task_id") else "Unknown Task"
    )
    exec_date = context.get("execution_date", datetime.datetime.now())
    exception = context.get("exception", "No exception info available")

    msg = (
        f"🚨 <b>Airflow Pipeline Failure Alert</b>\n"
        f"• <b>DAG:</b> {dag_id}\n"
        f"• <b>Task:</b> {task_id}\n"
        f"• <b>Execution Time:</b> {exec_date}\n"
        f"• <b>Error:</b> <code>{str(exception)[:250]}</code>"
    )
    send_telegram_alert(msg)
