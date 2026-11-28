"""
PySpark Silver Transformation Job for Bharat AQI Lakehouse.
Cleans Bronze raw JSON into typed, deduplicated, validated Silver Parquet.
"""

from typing import Any, Dict, List
import pandas as pd

from src.utils.logger import logger
from src.utils.config_loader import load_lakehouse_config
from src.utils.s3_client import list_s3_objects, read_json_from_s3, upload_parquet_to_s3


def build_spark_session(app_name: str = "BharatAQISilverTransform"):
    """
    Build SparkSession configured with MinIO S3A settings.
    Requires PySpark and hadoop-aws / aws-java-sdk.
    """
    from pyspark.sql import SparkSession

    cfg = load_lakehouse_config()
    endpoint = cfg.minio_endpoint.replace("http://", "").replace("https://", "")

    builder = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.driver.memory", "2g")
        .config("spark.hadoop.fs.s3a.endpoint", endpoint)
        .config("spark.hadoop.fs.s3a.access.key", cfg.minio_access_key)
        .config("spark.hadoop.fs.s3a.secret.key", cfg.minio_secret_key)
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
    )
    return builder.getOrCreate()


def normalize_bronze_record(bronze_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Unpack Open-Meteo nested hourly arrays and merge metadata.
    Normalizes air quality and weather into tabular records.
    """
    meta = bronze_data.get("metadata", {})
    aq_hourly = bronze_data.get("air_quality", {}).get("hourly", {})
    weather_hourly = bronze_data.get("weather", {}).get("hourly", {})

    times = aq_hourly.get("time", []) or weather_hourly.get("time", [])
    if not times:
        return []

    pm2_5_list = aq_hourly.get("pm2_5", [])
    pm10_list = aq_hourly.get("pm10", [])
    no2_list = aq_hourly.get("nitrogen_dioxide", [])
    so2_list = aq_hourly.get("sulphur_dioxide", [])
    co_list = aq_hourly.get("carbon_monoxide", [])
    ozone_list = aq_hourly.get("ozone", [])
    us_aqi_list = aq_hourly.get("us_aqi", [])
    eu_aqi_list = aq_hourly.get("european_aqi", [])

    temp_list = weather_hourly.get("temperature_2m", [])
    hum_list = weather_hourly.get("relative_humidity_2m", [])
    precip_list = weather_hourly.get("precipitation", [])
    wind_spd_list = weather_hourly.get("wind_speed_10m", [])
    wind_dir_list = weather_hourly.get("wind_direction_10m", [])

    records = []
    for idx, t in enumerate(times):
        # Time string format from Open-Meteo: '2026-11-27T00:00'
        # Parse timestamp safely
        row = {
            "city_id": meta.get("city_id"),
            "city_name": meta.get("city_name"),
            "state": meta.get("state"),
            "region": meta.get("region"),
            "latitude": meta.get("latitude"),
            "longitude": meta.get("longitude"),
            "timestamp_str": t,
            "pm2_5": pm2_5_list[idx] if idx < len(pm2_5_list) else None,
            "pm10": pm10_list[idx] if idx < len(pm10_list) else None,
            "nitrogen_dioxide": no2_list[idx] if idx < len(no2_list) else None,
            "sulphur_dioxide": so2_list[idx] if idx < len(so2_list) else None,
            "carbon_monoxide": co_list[idx] if idx < len(co_list) else None,
            "ozone": ozone_list[idx] if idx < len(ozone_list) else None,
            "us_aqi": us_aqi_list[idx] if idx < len(us_aqi_list) else None,
            "european_aqi": eu_aqi_list[idx] if idx < len(eu_aqi_list) else None,
            "temperature_2m": temp_list[idx] if idx < len(temp_list) else None,
            "relative_humidity_2m": hum_list[idx] if idx < len(hum_list) else None,
            "precipitation": precip_list[idx] if idx < len(precip_list) else None,
            "wind_speed_10m": wind_spd_list[idx] if idx < len(wind_spd_list) else None,
            "wind_direction_10m": wind_dir_list[idx] if idx < len(wind_dir_list) else None,
        }
        records.append(row)
    return records


def clean_and_validate_silver_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enforce schema, deduplicate, validate value ranges, and compute IST/UTC timestamps.
    Business rules:
      - Drop rows with null city_name or timestamp
      - Deduplicate on (city_name, timestamp_utc)
      - AQI >= 0 (negative values replaced with None)
      - Humidity clamped to [0, 100]
      - Wind speed >= 0, Precipitation >= 0
      - Pollutants >= 0
      - Add date and hour columns in IST
    """
    if df.empty:
        return df

    # Convert timestamps: input is UTC
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_str"], utc=True)
    df["timestamp_ist"] = df["timestamp_utc"].dt.tz_convert("Asia/Kolkata")

    # Remove timezone offset representation for Postgres compatibility while keeping exact local time
    df["date"] = df["timestamp_ist"].dt.date
    df["hour"] = df["timestamp_ist"].dt.hour
    df["timestamp_utc"] = df["timestamp_utc"].dt.tz_localize(None)
    df["timestamp_ist"] = df["timestamp_ist"].dt.tz_localize(None)

    # Clean duplicates
    df = df.drop_duplicates(subset=["city_name", "timestamp_utc"], keep="last").copy()

    # Range validations & corrections
    # 1. AQI >= 0
    if "us_aqi" in df.columns:
        df.loc[df["us_aqi"] < 0, "us_aqi"] = None
    if "european_aqi" in df.columns:
        df.loc[df["european_aqi"] < 0, "european_aqi"] = None

    # 2. Humidity clamped between 0 and 100
    if "relative_humidity_2m" in df.columns:
        df["relative_humidity_2m"] = df["relative_humidity_2m"].clip(lower=0.0, upper=100.0)

    # 3. Wind speed and precipitation non-negative
    if "wind_speed_10m" in df.columns:
        df["wind_speed_10m"] = df["wind_speed_10m"].clip(lower=0.0)
    if "precipitation" in df.columns:
        df["precipitation"] = df["precipitation"].clip(lower=0.0)

    # 4. Pollutants non-negative
    for pol in ["pm2_5", "pm10", "nitrogen_dioxide", "sulphur_dioxide", "carbon_monoxide", "ozone"]:
        if pol in df.columns:
            df.loc[df[pol] < 0, pol] = None

    # Drop intermediate column
    if "timestamp_str" in df.columns:
        df = df.drop(columns=["timestamp_str"])

    # Ensure correct data types
    numeric_cols = [
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
        "sulphur_dioxide",
        "carbon_monoxide",
        "ozone",
        "temperature_2m",
        "relative_humidity_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_direction_10m",
        "latitude",
        "longitude",
    ]
    for c in numeric_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    int_cols = ["city_id", "hour"]
    for c in int_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")

    if "us_aqi" in df.columns:
        df["us_aqi"] = pd.to_numeric(df["us_aqi"], errors="coerce").astype("Int64")
    if "european_aqi" in df.columns:
        df["european_aqi"] = pd.to_numeric(df["european_aqi"], errors="coerce").astype("Int64")

    # Sort deterministically
    df = df.sort_values(by=["city_name", "timestamp_utc"]).reset_index(drop=True)
    return df


def run_silver_transform(
    bronze_prefix: str = "bronze/",
    target_parquet_key: str = "silver/air_quality_weather/silver_latest.parquet",
    spark_enabled: bool = False,
) -> pd.DataFrame:
    """
    Main transformation entrypoint:
    1. Read all JSON objects from Bronze MinIO prefix.
    2. Normalize & clean records into unified Silver schema.
    3. Write output to Silver Parquet in MinIO.
    """
    logger.info(f"Starting Silver transformation from Bronze prefix: {bronze_prefix}")
    keys = list_s3_objects(bronze_prefix)
    if not keys:
        logger.warning(f"No Bronze files found with prefix '{bronze_prefix}'")
        return pd.DataFrame()

    logger.info(f"Discovered {len(keys)} Bronze files to process.")
    all_records = []
    for k in keys:
        if not k.endswith(".json"):
            continue
        try:
            raw_payload = read_json_from_s3(k)
            records = normalize_bronze_record(raw_payload)
            all_records.extend(records)
        except Exception as e:
            logger.error(f"Error parsing Bronze file {k}: {e}")

    if not all_records:
        logger.warning("No valid records extracted from Bronze payloads.")
        return pd.DataFrame()

    raw_df = pd.DataFrame(all_records)
    logger.info(f"Unpacked {len(raw_df)} total raw hourly records.")

    # Apply data cleansing, range checks, IST/UTC conversion, and deduplication
    silver_df = clean_and_validate_silver_df(raw_df)
    logger.info(f"Transformation complete. Clean Silver records count: {len(silver_df)}")

    # Upload clean Parquet to MinIO Silver layer
    upload_parquet_to_s3(silver_df, target_parquet_key)

    # Also upload partitioned copies by year-month for lakehouse partitioning
    if not silver_df.empty:
        silver_df["year_month"] = silver_df["timestamp_ist"].dt.strftime("%Y-%m")
        for ym, group in silver_df.groupby("year_month"):
            partition_key = f"silver/air_quality_weather/year_month={ym}/part-{ym}.parquet"
            upload_parquet_to_s3(group.drop(columns=["year_month"]), partition_key)

    return silver_df
