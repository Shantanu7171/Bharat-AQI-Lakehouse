"""PostgreSQL database client and idempotent upsert helpers."""

import os
from typing import Optional
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.utils.logger import logger
from src.utils.config_loader import load_lakehouse_config


def get_db_url(db_name: Optional[str] = None) -> str:
    """Build PostgreSQL connection URL with support for Streamlit Secrets and Cloud DBs (Neon/Supabase)."""
    # 1. Check direct DATABASE_URL from environment or Streamlit secrets
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        try:
            import streamlit as st

            if hasattr(st, "secrets"):
                if "DATABASE_URL" in st.secrets:
                    db_url = str(st.secrets["DATABASE_URL"])
                elif "POSTGRES_HOST" in st.secrets:
                    s = st.secrets
                    host = s.get("POSTGRES_HOST")
                    user = s.get("POSTGRES_USER", "postgres")
                    pwd = s.get("POSTGRES_PASSWORD", "")
                    port = s.get("POSTGRES_PORT", "5432")
                    db = s.get("WAREHOUSE_DB", s.get("POSTGRES_DB", "warehouse"))
                    ssl = "?sslmode=require" if ("neon.tech" in str(host) or "supabase" in str(host)) else ""
                    return f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}{ssl}"
        except Exception:
            pass

    if db_url:
        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
        elif db_url.startswith("postgresql://") and not db_url.startswith("postgresql+psycopg2://"):
            db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return db_url

    cfg = load_lakehouse_config()
    target_db = db_name or cfg.postgres_db
    host = cfg.postgres_host
    # If running outside docker (e.g. localhost), check if host needs override
    if host == "postgres" and not os.path.exists("/.dockerenv") and not os.getenv("RUNNING_IN_DOCKER"):
        # Could be local test connecting to localhost:5432
        host = os.getenv("POSTGRES_HOST_OVERRIDE", "localhost")
    ssl = "?sslmode=require" if ("neon.tech" in str(host) or "supabase" in str(host)) else ""
    return (
        f"postgresql+psycopg2://{cfg.postgres_user}:{cfg.postgres_password}@{host}:{cfg.postgres_port}/{target_db}{ssl}"
    )


_engine: Optional[Engine] = None


def get_db_engine(db_name: Optional[str] = None) -> Engine:
    """Return a cached SQLAlchemy engine with connection pooling."""
    global _engine
    if _engine is None:
        url = get_db_url(db_name)
        _engine = create_engine(
            url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 10},
        )
    return _engine


def init_warehouse_db() -> None:
    """Initialize necessary schemas and tables in the PostgreSQL warehouse."""
    engine = get_db_engine()
    ddl = """
    CREATE SCHEMA IF NOT EXISTS bronze;
    CREATE SCHEMA IF NOT EXISTS silver;
    CREATE SCHEMA IF NOT EXISTS gold;
    CREATE SCHEMA IF NOT EXISTS quality;

    CREATE TABLE IF NOT EXISTS silver.silver_air_quality_weather (
        city_id INT,
        city_name VARCHAR(64) NOT NULL,
        state VARCHAR(64),
        region VARCHAR(32),
        latitude NUMERIC(8, 4),
        longitude NUMERIC(8, 4),
        timestamp_utc TIMESTAMP NOT NULL,
        timestamp_ist TIMESTAMP NOT NULL,
        date DATE NOT NULL,
        hour INT NOT NULL,
        pm2_5 NUMERIC(8, 2),
        pm10 NUMERIC(8, 2),
        nitrogen_dioxide NUMERIC(8, 2),
        sulphur_dioxide NUMERIC(8, 2),
        carbon_monoxide NUMERIC(8, 2),
        ozone NUMERIC(8, 2),
        us_aqi INT,
        european_aqi INT,
        temperature_2m NUMERIC(6, 2),
        relative_humidity_2m NUMERIC(6, 2),
        precipitation NUMERIC(6, 2),
        wind_speed_10m NUMERIC(6, 2),
        wind_direction_10m NUMERIC(6, 2),
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (city_name, timestamp_utc)
    );

    CREATE TABLE IF NOT EXISTS quality.alert_history (
        alert_id SERIAL PRIMARY KEY,
        city_name VARCHAR(64) NOT NULL,
        aqi INT NOT NULL,
        category VARCHAR(32) NOT NULL,
        alert_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_silver_city_ts 
        ON silver.silver_air_quality_weather (city_name, timestamp_utc);
    CREATE INDEX IF NOT EXISTS idx_silver_date 
        ON silver.silver_air_quality_weather (date);
    """
    with engine.begin() as conn:
        conn.execute(text(ddl))
    logger.info("Initialized warehouse schemas and tables successfully.")


def upsert_silver_to_postgres(df: pd.DataFrame) -> int:
    """
    Idempotently upsert clean Silver DataFrame into PostgreSQL warehouse.
    Uses a temporary staging table and ON CONFLICT (city_name, timestamp_utc) DO UPDATE.
    Guarantees no duplicate records on backfill or re-runs.
    """
    if df.empty:
        logger.warning("No records in DataFrame to upsert.")
        return 0

    init_warehouse_db()
    engine = get_db_engine()

    staging_table = "stg_silver_air_quality_weather"
    target_table = "silver.silver_air_quality_weather"

    # Ensure required columns are present in df
    expected_cols = [
        "city_id",
        "city_name",
        "state",
        "region",
        "latitude",
        "longitude",
        "timestamp_utc",
        "timestamp_ist",
        "date",
        "hour",
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
        "sulphur_dioxide",
        "carbon_monoxide",
        "ozone",
        "us_aqi",
        "european_aqi",
        "temperature_2m",
        "relative_humidity_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_direction_10m",
    ]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = None

    with engine.begin() as conn:
        # Create temp staging table
        conn.execute(text(f"DROP TABLE IF EXISTS {staging_table};"))
        conn.execute(text(f"CREATE TEMP TABLE {staging_table} (LIKE {target_table} INCLUDING ALL);"))

        # Bulk copy to staging table
        df[expected_cols].to_sql(
            staging_table,
            con=conn,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )

        # Execute idempotent MERGE / ON CONFLICT statement
        upsert_sql = f"""
        INSERT INTO {target_table} (
            city_id, city_name, state, region, latitude, longitude,
            timestamp_utc, timestamp_ist, date, hour,
            pm2_5, pm10, nitrogen_dioxide, sulphur_dioxide, carbon_monoxide, ozone,
            us_aqi, european_aqi, temperature_2m, relative_humidity_2m,
            precipitation, wind_speed_10m, wind_direction_10m, ingestion_timestamp
        )
        SELECT 
            city_id, city_name, state, region, latitude, longitude,
            timestamp_utc, timestamp_ist, date, hour,
            pm2_5, pm10, nitrogen_dioxide, sulphur_dioxide, carbon_monoxide, ozone,
            us_aqi, european_aqi, temperature_2m, relative_humidity_2m,
            precipitation, wind_speed_10m, wind_direction_10m, CURRENT_TIMESTAMP
        FROM {staging_table}
        ON CONFLICT (city_name, timestamp_utc)
        DO UPDATE SET
            pm2_5 = EXCLUDED.pm2_5,
            pm10 = EXCLUDED.pm10,
            nitrogen_dioxide = EXCLUDED.nitrogen_dioxide,
            sulphur_dioxide = EXCLUDED.sulphur_dioxide,
            carbon_monoxide = EXCLUDED.carbon_monoxide,
            ozone = EXCLUDED.ozone,
            us_aqi = EXCLUDED.us_aqi,
            european_aqi = EXCLUDED.european_aqi,
            temperature_2m = EXCLUDED.temperature_2m,
            relative_humidity_2m = EXCLUDED.relative_humidity_2m,
            precipitation = EXCLUDED.precipitation,
            wind_speed_10m = EXCLUDED.wind_speed_10m,
            wind_direction_10m = EXCLUDED.wind_direction_10m,
            ingestion_timestamp = CURRENT_TIMESTAMP;
        """
        result = conn.execute(text(upsert_sql))
        row_count = result.rowcount
        conn.execute(text(f"DROP TABLE IF EXISTS {staging_table};"))

    logger.info(f"Successfully upserted {row_count} rows into {target_table}.")
    return row_count
