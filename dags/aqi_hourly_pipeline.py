"""
Bharat AQI Lakehouse - Hourly Ingestion and Medallion Pipeline DAG.
Orchestrates Open-Meteo Ingestion (Dynamic Task Mapping) -> PySpark Silver -> Great Expectations -> Postgres Idempotent Load -> dbt Gold -> Telegram Alerts.
"""

from datetime import datetime, timedelta
import os
import sys
from typing import Any, Dict, List

from airflow.decorators import dag, task
from airflow.operators.bash import BashOperator

# Add src to sys.path
sys.path.insert(0, "/opt/airflow")
sys.path.insert(0, "/opt/airflow/src")

from src.utils.logger import logger
from src.utils.config_loader import load_cities_config
from src.ingestion.fetcher import fetch_city_data_to_bronze
from src.transform.pyspark_silver import run_silver_transform
from src.quality.ge_checkpoint import run_data_quality_checks
from src.transform.postgres_loader import load_silver_parquet_to_postgres
from src.alerts.telegram_bot import airflow_dag_failure_alert, check_and_send_aqi_alerts

DEFAULT_ARGS = {
    "owner": "bharat-aqi",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
    "on_failure_callback": airflow_dag_failure_alert,
}


@dag(
    dag_id="aqi_hourly_medallion_pipeline",
    default_args=DEFAULT_ARGS,
    description="Hourly Medallion Lakehouse Pipeline for 20 Indian Cities",
    schedule="0 * * * *",  # Run every hour
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["lakehouse", "medallion", "air_quality", "open_meteo"],
)
def aqi_hourly_pipeline():

    @task
    def get_cities_list() -> List[Dict[str, Any]]:
        """Load list of 20 target Indian cities as serializable dicts."""
        cities = load_cities_config()
        return [c.model_dump() for c in cities]

    @task(max_active_tis_per_dag=5)
    def ingest_city_bronze(city_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch raw Open-Meteo AQ & Weather and write JSON to MinIO Bronze layer."""
        from src.utils.config_loader import CityConfig

        city = CityConfig(**city_dict)
        return fetch_city_data_to_bronze(city=city, past_days=2)

    @task
    def transform_to_silver(bronze_results: List[Dict[str, Any]]) -> str:
        """PySpark Silver job: clean, deduplicate, validate, IST/UTC timestamps -> Parquet."""
        logger.info(f"Ingested {len(bronze_results)} cities to Bronze. Triggering Silver transform...")
        silver_key = "silver/air_quality_weather/silver_latest.parquet"
        df = run_silver_transform(bronze_prefix="bronze/", target_parquet_key=silver_key)
        logger.info(f"Silver transform complete. Generated {len(df)} clean rows.")
        return silver_key

    @task
    def data_quality_checkpoint(silver_key: str) -> bool:
        """Great Expectations checkpoint on Silver layer. Fails DAG if quality checks fail."""
        res = run_data_quality_checks(silver_s3_key=silver_key)
        return res["success"]

    @task
    def upsert_silver_to_postgres(silver_key: str) -> int:
        """Idempotently upsert clean Silver Parquet into PostgreSQL warehouse."""
        rows = load_silver_parquet_to_postgres(silver_s3_key=silver_key)
        return rows

    # Run dbt build (models + tests + seeds) inside dbt project directory
    dbt_build_gold = BashOperator(
        task_id="dbt_build_gold_models",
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

    @task
    def send_hazardous_alerts(silver_key: str) -> int:
        """Scan latest AQI and send Telegram alerts if AQI > 200 with 6-hour rate-limiting."""
        from src.utils.s3_client import read_parquet_from_s3

        df = read_parquet_from_s3(silver_key)
        count = check_and_send_aqi_alerts(df, threshold=200)
        logger.info(f"Telegram alerts evaluation complete. Alerts dispatched: {count}")
        return count

    # Orchestrate pipeline flow with TaskFlow API & Dynamic Task Mapping
    cities = get_cities_list()
    bronze_outputs = ingest_city_bronze.expand(city_dict=cities)
    silver_key = transform_to_silver(bronze_outputs)
    ge_status = data_quality_checkpoint(silver_key)
    pg_upsert = upsert_silver_to_postgres(silver_key)
    alerts = send_hazardous_alerts(silver_key)

    # Dependencies
    ge_status >> pg_upsert >> dbt_build_gold >> alerts


aqi_hourly_pipeline_dag = aqi_hourly_pipeline()
