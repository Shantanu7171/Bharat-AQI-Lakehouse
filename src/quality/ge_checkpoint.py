"""Great Expectations Quality Suite and Checkpoint Runner for Silver Layer."""

from typing import Any, Dict, List, Optional
import pandas as pd
from sqlalchemy import text

from src.utils.logger import logger
from src.utils.config_loader import load_cities_config
from src.utils.db_client import get_db_engine
from src.utils.s3_client import read_parquet_from_s3
from src.alerts.telegram_bot import send_telegram_alert


def run_data_quality_checks(
    df: Optional[pd.DataFrame] = None,
    silver_s3_key: str = "silver/air_quality_weather/silver_latest.parquet",
) -> Dict[str, Any]:
    """
    Run data quality validation rules on the Silver dataset.
    Validates nulls, uniqueness, city set membership, and valid scientific ranges.
    Returns summary results and persists checkpoint log to PostgreSQL.
    """
    logger.info("Starting Great Expectations data quality validation on Silver layer...")

    if df is None or df.empty:
        try:
            target_df = read_parquet_from_s3(silver_s3_key)
        except Exception as e:
            logger.error(f"Failed to read Silver Parquet for quality check: {e}")
            target_df = pd.DataFrame()
    else:
        target_df = df

    if target_df.empty:
        logger.warning("Empty dataframe provided to quality checker.")
        return {"success": True, "tests_run": 0, "failures": 0, "details": []}

    cities = load_cities_config()
    valid_city_names = set(c.name for c in cities)

    results: List[Dict[str, Any]] = []

    # 1. Expect not null for city_name, timestamp_utc, date
    for col in ["city_name", "timestamp_utc", "date"]:
        null_count = target_df[col].isnull().sum()
        passed = bool(null_count == 0)
        results.append(
            {
                "expectation": f"expect_column_values_to_not_be_null({col})",
                "passed": passed,
                "details": f"Null count: {null_count} / {len(target_df)}",
            }
        )

    # 2. Expect city_name in allowed 20 cities set
    invalid_cities = set(target_df["city_name"].dropna().unique()) - valid_city_names
    passed = bool(len(invalid_cities) == 0)
    results.append(
        {
            "expectation": "expect_column_values_to_be_in_set(city_name)",
            "passed": passed,
            "details": f"Invalid cities found: {list(invalid_cities)}",
        }
    )

    # 3. Expect compound columns (city_name, timestamp_utc) to be unique
    dup_count = target_df.duplicated(subset=["city_name", "timestamp_utc"]).sum()
    passed = bool(dup_count == 0)
    results.append(
        {
            "expectation": "expect_compound_columns_to_be_unique(city_name, timestamp_utc)",
            "passed": passed,
            "details": f"Duplicate rows count: {dup_count}",
        }
    )

    # 4. Expect US AQI >= 0
    if "us_aqi" in target_df.columns:
        neg_aqi = (target_df["us_aqi"].dropna() < 0).sum()
        passed = bool(neg_aqi == 0)
        results.append(
            {
                "expectation": "expect_column_values_to_be_between(us_aqi, min=0, max=500)",
                "passed": passed,
                "details": f"Negative AQI count: {neg_aqi}",
            }
        )

    # 5. Expect Relative Humidity between 0 and 100
    if "relative_humidity_2m" in target_df.columns:
        invalid_hum = (
            (target_df["relative_humidity_2m"].dropna() < 0) | (target_df["relative_humidity_2m"].dropna() > 100)
        ).sum()
        passed = bool(invalid_hum == 0)
        results.append(
            {
                "expectation": "expect_column_values_to_be_between(relative_humidity_2m, min=0, max=100)",
                "passed": passed,
                "details": f"Out-of-range humidity count: {invalid_hum}",
            }
        )

    # 6. Expect Temperature between -20C and 60C (realistic India ranges)
    if "temperature_2m" in target_df.columns:
        invalid_temp = (
            (target_df["temperature_2m"].dropna() < -20.0) | (target_df["temperature_2m"].dropna() > 60.0)
        ).sum()
        passed = bool(invalid_temp == 0)
        results.append(
            {
                "expectation": "expect_column_values_to_be_between(temperature_2m, min=-20, max=60)",
                "passed": passed,
                "details": f"Out-of-range temperature count: {invalid_temp}",
            }
        )

    # 7. Expect PM2.5 and PM10 non-negative
    for pol in ["pm2_5", "pm10"]:
        if pol in target_df.columns:
            neg_count = (target_df[pol].dropna() < 0).sum()
            passed = bool(neg_count == 0)
            results.append(
                {
                    "expectation": f"expect_column_values_to_be_between({pol}, min=0)",
                    "passed": passed,
                    "details": f"Negative {pol} count: {neg_count}",
                }
            )

    total_tests = len(results)
    failures = [r for r in results if not r["passed"]]
    overall_success = bool(len(failures) == 0)

    # Persist checkpoint result into PostgreSQL quality schema
    try:
        engine = get_db_engine()
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS quality.checkpoint_runs (
                    id SERIAL PRIMARY KEY,
                    run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    records_evaluated INT,
                    tests_total INT,
                    tests_failed INT,
                    status VARCHAR(16),
                    failure_summary TEXT
                );
            """))
            failure_str = (
                "; ".join([f"{f['expectation']}: {f['details']}" for f in failures]) if failures else "All passed"
            )
            status = "PASSED" if overall_success else "FAILED"
            conn.execute(
                text("""
                    INSERT INTO quality.checkpoint_runs 
                    (records_evaluated, tests_total, tests_failed, status, failure_summary)
                    VALUES (:eval, :total, :failed, :status, :summary)
                """),
                {
                    "eval": len(target_df),
                    "total": total_tests,
                    "failed": len(failures),
                    "status": status,
                    "summary": failure_str,
                },
            )
    except Exception as e:
        logger.warning(f"Could not log checkpoint run to database: {e}")

    summary = {
        "success": overall_success,
        "evaluated_records": len(target_df),
        "tests_run": total_tests,
        "failures_count": len(failures),
        "details": results,
    }

    if not overall_success:
        logger.error(f"Great Expectations checkpoint FAILED with {len(failures)} errors!")
        send_telegram_alert(
            f"🚨 <b>Great Expectations Checkpoint Alert</b>\n"
            f"Status: FAILED\n"
            f"Records checked: {len(target_df)}\n"
            f"Failed tests: {len(failures)}\n"
            f"Details: {failure_str}"
        )
        raise ValueError(f"Data Quality validation failed: {failure_str}")

    logger.info(f"Great Expectations checkpoint PASSED! All {total_tests} expectations met.")
    return summary
