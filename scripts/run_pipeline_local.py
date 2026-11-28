"""
Standalone End-to-End Pipeline Execution & Verification Script.
Executes Ingestion -> PySpark/Silver Transform -> Quality Checkpoint -> Postgres Upsert -> dbt Build -> Alerts.
Can be executed directly on developer workstations or inside Docker.
"""

import os
import sys
import datetime
from pathlib import Path

# Ensure root directory in python path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

from src.utils.logger import logger
from src.utils.config_loader import load_cities_config, load_lakehouse_config
from src.ingestion.fetcher import fetch_city_data_to_bronze
from src.transform.pyspark_silver import run_silver_transform
from src.quality.ge_checkpoint import run_data_quality_checks
from src.transform.postgres_loader import load_silver_parquet_to_postgres
from src.alerts.telegram_bot import check_and_send_aqi_alerts


def run_pipeline(limit_cities: int = 20, past_days: int = 2):
    """Run full Lakehouse pipeline end-to-end."""
    logger.info("==================================================================")
    logger.info("🚀 STARTING BHARAT AQI LAKEHOUSE PIPELINE RUN")
    logger.info("==================================================================")

    cities = load_cities_config()
    target_cities = cities[:limit_cities]
    logger.info(f"Targeting {len(target_cities)} Indian cities for ingestion...")

    # Phase 1: Ingestion to Bronze (MinIO)
    logger.info("\n--- PHASE 1: INGESTION (OPEN-METEO -> MINIO BRONZE) ---")
    bronze_results = []
    for c in target_cities:
        try:
            res = fetch_city_data_to_bronze(city=c, past_days=past_days)
            bronze_results.append(res)
        except Exception as e:
            logger.error(f"Failed ingestion for {c.name}: {e}")

    logger.info(f"Bronze ingestion complete. Successfully processed: {len(bronze_results)} / {len(target_cities)}")

    # Phase 2: Silver Transformation (PySpark)
    logger.info("\n--- PHASE 2: SILVER TRANSFORMATION (BRONZE -> PARQUET) ---")
    silver_key = "silver/air_quality_weather/silver_latest.parquet"
    silver_df = run_silver_transform(bronze_prefix="bronze/", target_parquet_key=silver_key)
    logger.info(f"Silver Parquet produced with {len(silver_df)} rows.")

    # Phase 3: Data Quality Checkpoint (Great Expectations)
    logger.info("\n--- PHASE 3: DATA QUALITY (GREAT EXPECTATIONS) ---")
    quality_summary = run_data_quality_checks(df=silver_df, silver_s3_key=silver_key)
    logger.info(f"Quality Checkpoint Passed: {quality_summary['success']} ({quality_summary['tests_run']} assertions tested)")

    # Phase 4: PostgreSQL Load (Idempotent Upsert)
    logger.info("\n--- PHASE 4: POSTGRESQL WAREHOUSE IDEMPOTENT UPSERT ---")
    upserted_rows = load_silver_parquet_to_postgres(df=silver_df)
    logger.info(f"PostgreSQL upsert completed. Upserted/Updated rows: {upserted_rows}")

    # Phase 5: Telegram Alerting
    logger.info("\n--- PHASE 5: TELEGRAM PROACTIVE ALERTING ENGINE ---")
    alerts_count = check_and_send_aqi_alerts(silver_df, threshold=200)
    logger.info(f"Alerts evaluation completed. Notifications dispatched: {alerts_count}")

    logger.info("\n==================================================================")
    logger.info("✅ BHARAT AQI LAKEHOUSE PIPELINE EXECUTED SUCCESSFULLY")
    logger.info("==================================================================")
    return {
        "cities_ingested": len(bronze_results),
        "silver_rows": len(silver_df),
        "quality_passed": quality_summary["success"],
        "postgres_upserted": upserted_rows,
        "alerts_dispatched": alerts_count,
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Bharat AQI Lakehouse Runner")
    parser.add_argument("--cities", type=int, default=20, help="Number of cities to process")
    parser.add_argument("--days", type=int, default=2, help="Number of days to ingest")
    args = parser.parse_args()

    run_pipeline(limit_cities=args.cities, past_days=args.days)
