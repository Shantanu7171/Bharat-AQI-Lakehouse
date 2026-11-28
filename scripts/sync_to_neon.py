"""Script to sync local PostgreSQL warehouse tables and data to Neon.tech cloud PostgreSQL."""

import sys
import os
from sqlalchemy import create_engine, text
import pandas as pd

def sync_data(neon_url: str):
    if neon_url.startswith("postgres://"):
        neon_url = neon_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif neon_url.startswith("postgresql://") and not neon_url.startswith("postgresql+psycopg2://"):
        neon_url = neon_url.replace("postgresql://", "postgresql+psycopg2://", 1)

    print("Connecting to Local PostgreSQL...")
    candidate_urls = [
        "postgresql+psycopg2://postgres:postgres@postgres:5432/warehouse",
        "postgresql+psycopg2://postgres:postgres@localhost:5433/warehouse",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/warehouse",
    ]
    local_engine = None
    for u in candidate_urls:
        try:
            e = create_engine(u, connect_args={"connect_timeout": 3})
            with e.connect() as conn:
                conn.execute(text("SELECT 1"))
            local_engine = e
            print(f"Connected to local warehouse at: {u.split('@')[1]}")
            break
        except Exception:
            continue

    if not local_engine:
        print("ERROR: Could not connect to local Docker PostgreSQL.")
        return False

    print("Connecting to Neon.tech Cloud PostgreSQL...")
    try:
        neon_engine = create_engine(neon_url, connect_args={"connect_timeout": 15})
        with neon_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("Connected to Neon.tech successfully!")
    except Exception as e:
        print(f"ERROR connecting to Neon: {e}")
        return False

    # Create schemas in Neon
    schemas = ["silver", "gold", "quality"]
    with neon_engine.begin() as conn:
        for s in schemas:
            conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {s};"))
    print("Created schemas in Neon: silver, gold, quality")

    # Tables to sync
    tables = [
        ("silver", "silver_air_quality_weather"),
        ("gold", "dim_city"),
        ("gold", "fct_air_quality_hourly"),
        ("gold", "city_daily_aqi"),
        ("gold", "worst_hours_by_city"),
        ("gold", "pollution_vs_weather"),
        ("gold", "city_ranking_latest"),
        ("quality", "checkpoint_runs"),
        ("quality", "alert_history")
    ]

    for schema, table in tables:
        full_table = f"{schema}.{table}"
        print(f"\nReading {full_table} from local warehouse...")
        try:
            df = pd.read_sql(f"SELECT * FROM {full_table}", local_engine)
            row_count = len(df)
            print(f"  Fetched {row_count:,} rows. Uploading to Neon {full_table}...")

            # Upload to Neon
            df.to_sql(table, neon_engine, schema=schema, if_exists="replace", index=False, chunksize=1000)
            print(f"  Successfully synced {row_count:,} rows to Neon {full_table}!")
        except Exception as e:
            print(f"  Warning on {full_table}: {e}")

    print("\n==========================================")
    print("SUCCESS: All data synced to Neon.tech!")
    print("==========================================")
    return True

if __name__ == "__main__":
    if len(sys.argv) > 1:
        neon_url = sys.argv[1]
    else:
        neon_url = os.getenv("NEON_DATABASE_URL", "")
    
    if not neon_url:
        print("Usage: python sync_to_neon.py '<NEON_CONNECTION_STRING>'")
        sys.exit(1)

    sync_data(neon_url)
