"""S3 / MinIO storage utilities for Bharat AQI Lakehouse."""

import io
import json
import os
from typing import Any, Dict, List, Optional
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
import pandas as pd

from src.utils.logger import logger
from src.utils.config_loader import load_lakehouse_config


def get_s3_client():
    """Build and return an S3 client configured for MinIO."""
    cfg = load_lakehouse_config()
    endpoint = cfg.minio_endpoint
    access_key = cfg.minio_access_key
    secret_key = cfg.minio_secret_key

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="us-east-1",
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def ensure_bucket_exists(bucket_name: Optional[str] = None) -> bool:
    """Ensure the target lakehouse bucket exists in MinIO."""
    cfg = load_lakehouse_config()
    target_bucket = bucket_name or cfg.minio_bucket
    s3 = get_s3_client()
    try:
        s3.head_bucket(Bucket=target_bucket)
        return True
    except ClientError:
        try:
            s3.create_bucket(Bucket=target_bucket)
            logger.info(f"Created MinIO bucket '{target_bucket}'")
            return True
        except Exception as e:
            logger.error(f"Failed to create bucket '{target_bucket}': {e}")
            raise


def upload_json_to_s3(
    data: Dict[str, Any],
    s3_key: str,
    bucket_name: Optional[str] = None,
) -> str:
    """Upload a Python dictionary as a JSON file to S3/MinIO."""
    cfg = load_lakehouse_config()
    target_bucket = bucket_name or cfg.minio_bucket
    s3 = get_s3_client()
    ensure_bucket_exists(target_bucket)

    body = json.dumps(data, indent=2).encode("utf-8")
    s3.put_object(
        Bucket=target_bucket,
        Key=s3_key,
        Body=body,
        ContentType="application/json",
    )
    logger.debug(f"Uploaded JSON to s3://{target_bucket}/{s3_key}")
    return f"s3://{target_bucket}/{s3_key}"


def read_json_from_s3(
    s3_key: str,
    bucket_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Read a JSON file from S3/MinIO."""
    cfg = load_lakehouse_config()
    target_bucket = bucket_name or cfg.minio_bucket
    s3 = get_s3_client()

    response = s3.get_object(Bucket=target_bucket, Key=s3_key)
    content = response["Body"].read().decode("utf-8")
    return json.loads(content)


def upload_parquet_to_s3(
    df: pd.DataFrame,
    s3_key: str,
    bucket_name: Optional[str] = None,
) -> str:
    """Upload a pandas DataFrame as a Parquet file to S3/MinIO."""
    cfg = load_lakehouse_config()
    target_bucket = bucket_name or cfg.minio_bucket
    s3 = get_s3_client()
    ensure_bucket_exists(target_bucket)

    buffer = io.BytesIO()
    df.to_parquet(buffer, index=False, engine="pyarrow")
    buffer.seek(0)

    s3.put_object(
        Bucket=target_bucket,
        Key=s3_key,
        Body=buffer.getvalue(),
        ContentType="application/octet-stream",
    )
    logger.info(f"Uploaded Parquet with {len(df)} rows to s3://{target_bucket}/{s3_key}")
    return f"s3://{target_bucket}/{s3_key}"


def read_parquet_from_s3(
    s3_key: str,
    bucket_name: Optional[str] = None,
) -> pd.DataFrame:
    """Read a Parquet file from S3/MinIO into a pandas DataFrame."""
    cfg = load_lakehouse_config()
    target_bucket = bucket_name or cfg.minio_bucket
    s3 = get_s3_client()

    response = s3.get_object(Bucket=target_bucket, Key=s3_key)
    buffer = io.BytesIO(response["Body"].read())
    return pd.read_parquet(buffer, engine="pyarrow")


def list_s3_objects(
    prefix: str,
    bucket_name: Optional[str] = None,
) -> List[str]:
    """List all S3 object keys matching a prefix in the bucket."""
    cfg = load_lakehouse_config()
    target_bucket = bucket_name or cfg.minio_bucket
    s3 = get_s3_client()

    keys = []
    paginator = s3.get_paginator("list_objects_v2")
    try:
        for page in paginator.paginate(Bucket=target_bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                keys.append(obj["Key"])
    except ClientError as e:
        logger.warning(f"Error listing S3 objects with prefix '{prefix}': {e}")
    return keys
