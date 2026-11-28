"""
Bharat AQI Lakehouse - Historical Backfill DAG.
Loads the last 12 months of historical data in date-range chunks safely and resumably.
"""

from datetime import datetime, timedelta
import os
import sys
from typing import Any, Dict, List

from airflow.decorators import dag, task
from airflow.operators.bash import BashOperator

sys.path.insert(0, "/opt/airflow")
sys.path.insert(0, "/opt/airflow/src")

from src.utils.logger import logger
from src.utils.config_loader import load_cities_config
from src.ingestion.fetcher import fetch_city_data_to_bronze
from src.transform.pyspark_silver import run_silver_transform
from src.quality.ge_checkpoint import run_data_quality_checks
from src.transform.postgres_loader import load_silver_parquet_to_postgres
from src.alerts.telegram_bot import airflow_dag_failure_alert

DEFAULT_ARGS = {
    "owner": "bharat-aqi",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": airflow_dag_failure_alert,
}


@dag(
    dag_id="aqi_historical_backfill",
    default_args=DEFAULT_ARGS,
    description="Manual Historical Backfill DAG for Bharat AQI (up to 12 months in safe chunks)",
    schedule=None,  # Manually triggered
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    params={
        "months_to_backfill": 3,  # Safe default to avoid API rate limits, configurable up to 12
        "chunk_days": 30,
    },
    tags=["backfill", "lakehouse", "historical"],
)
def aqi_historical_backfill():

    @task
    def calculate_backfill_chunks(**context) -> List[Dict[str, str]]:
        """Divide the backfill date range into safe, discrete monthly chunks."""
        params = context.get("params", {})
        months = int(params.get("months_to_backfill", 3))
        chunk_days = int(params.get("chunk_days", 30))

        end_date = datetime.now().date()
        total_days = months * 30
        chunks = []

        current_end = end_date
        while total_days > 0:
            days_in_chunk = min(chunk_days, total_days)
            current_start = current_end - timedelta(days=days_in_chunk)
            chunks.append(
                {
                    "start_date": current_start.strftime("%Y-%m-%d"),
                    "end_date": current_end.strftime("%Y-%m-%d"),
                }
            )
            current_end = current_start - timedelta(days=1)
            total_days -= days_in_chunk + 1

        logger.info(f"Planned {len(chunks)} historical backfill chunks: {chunks}")
        return chunks

    @task
    def backfill_cities_chunk(chunk: Dict[str, str]) -> Dict[str, Any]:
        """Fetch historical records for all 20 cities within a specific date chunk."""
        start = chunk["start_date"]
        end = chunk["end_date"]
        cities = load_cities_config()
        logger.info(f"Executing historical backfill chunk from {start} to {end} across {len(cities)} cities...")

        results = []
        for city in cities:
            try:
                res = fetch_city_data_to_bronze(
                    city=city,
                    past_days=None,
                    start_date=start,
                    end_date=end,
                    is_historical_archive=True,
                )
                results.append(res)
            except Exception as e:
                logger.error(f"Error backfilling {city.name} for chunk {start}-{end}: {e}")

        return {"chunk": chunk, "success_count": len(results)}

    @task
    def process_and_load_backfill(chunk_results: List[Dict[str, Any]]) -> str:
        """Run Silver transformation and load to PostgreSQL for all backfilled chunks."""
        logger.info("Transforming all accumulated Bronze data into Silver Parquet...")
        silver_key = "silver/air_quality_weather/silver_latest.parquet"
        df = run_silver_transform(bronze_prefix="bronze/", target_parquet_key=silver_key)

        # Run quality validations
        run_data_quality_checks(df=df)

        # Upsert into PostgreSQL (idempotent ON CONFLICT guarantees no duplicates)
        rows = load_silver_parquet_to_postgres(df=df)
        logger.info(f"Historical backfill load complete. Total rows upserted: {rows}")
        return silver_key

    dbt_build_gold = BashOperator(
        task_id="dbt_rebuild_gold_models",
        bash_command="cd /opt/airflow/dbt_project && dbt build --profiles-dir .",
        env={
            "POSTGRES_HOST": os.getenv("POSTGRES_HOST", "postgres"),
            "POSTGRES_PORT": os.getenv("POSTGRES_PORT", "5432"),
            "POSTGRES_USER": os.getenv("POSTGRES_USER", "postgres"),
            "POSTGRES_PASSWORD": os.getenv("POSTGRES_PASSWORD", "postgres"),
            "WAREHOUSE_DB": os.getenv("WAREHOUSE_DB", "warehouse"),
            "PATH": os.environ.get("PATH", ""),
        },
    )

    chunks = calculate_backfill_chunks()
    chunk_loads = backfill_cities_chunk.expand(chunk=chunks)
    silver_key = process_and_load_backfill(chunk_loads)
    silver_key >> dbt_build_gold


aqi_backfill_dag = aqi_historical_backfill()
