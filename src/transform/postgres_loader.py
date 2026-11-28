"""Loader to upsert transformed Silver Parquet data into PostgreSQL warehouse."""

from typing import Optional
import pandas as pd

from src.utils.logger import logger
from src.utils.s3_client import read_parquet_from_s3
from src.utils.db_client import upsert_silver_to_postgres


def load_silver_parquet_to_postgres(
    silver_s3_key: str = "silver/air_quality_weather/silver_latest.parquet",
    df: Optional[pd.DataFrame] = None,
) -> int:
    """
    Read Silver Parquet from MinIO (or use passed DataFrame)
    and idempotently upsert into PostgreSQL warehouse.
    """
    if df is not None and not df.empty:
        target_df = df
    else:
        logger.info(f"Reading Silver Parquet from s3://{silver_s3_key}")
        target_df = read_parquet_from_s3(silver_s3_key)

    if target_df.empty:
        logger.warning("Silver dataset is empty. Nothing to load to Postgres.")
        return 0

    rows_upserted = upsert_silver_to_postgres(target_df)
    logger.info(f"Silver layer to PostgreSQL loading complete. Rows upserted: {rows_upserted}")
    return rows_upserted
