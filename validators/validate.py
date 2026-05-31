import json
import logging
import boto3
import awswrangler as wr
from datetime import datetime, timezone

from validators.schemas import SCHEMAS
from config.settings import AWS_REGION, S3_BUCKET_LANDING

log = logging.getLogger(__name__)


def validate(s3_path: str, table: str):
    """Read parquet from S3, validate against schema. Returns df or None."""
    schema = SCHEMAS[table]
    session = boto3.Session(region_name=AWS_REGION)
    df = wr.s3.read_parquet(s3_path, boto3_session=session)
    errors = []

    # Column check
    missing = set(schema["expected_columns"]) - set(df.columns)
    if missing:
        errors.append(f"Missing columns: {missing}")

    # Null check
    for col in schema["required_non_null"]:
        if col in df.columns and df[col].isnull().any():
            errors.append(f"Nulls in required column: {col}")

    # Type check
    for col, expected in schema["expected_dtypes"].items():
        if col in df.columns and str(df[col].dtype) != expected:
            errors.append(
                f"Type mismatch {col}: expected {expected}, got {str(df[col].dtype)}")

    if errors:
        log.error(f"Validation failed for {table}: {errors}")
        _quarantine(s3_path, table, errors)
        return None

    log.info(f"Validation passed for {table}")
    return df


def _quarantine(s3_path: str, table: str, errors: list):
    """Move failed file to quarantine and write validation report."""
    s3 = boto3.client("s3", region_name=AWS_REGION)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    src_key = s3_path.replace(f"s3://{S3_BUCKET_LANDING}/", "")

    # Move to quarantine
    s3.copy_object(
        Bucket=S3_BUCKET_LANDING,
        CopySource={"Bucket": S3_BUCKET_LANDING, "Key": src_key},
        Key=f"quarantine/{table}/day={day}/{table}.parquet"
    )
    s3.delete_object(Bucket=S3_BUCKET_LANDING, Key=src_key)

    # Write report
    report = {
        "table":        table,
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "status":       "failed",
        "errors":       errors
    }
    s3.put_object(
        Bucket=S3_BUCKET_LANDING,
        Key=f"quarantine/{table}/day={day}/validation_report.json",
        Body=json.dumps(report, indent=2).encode(),
        ContentType="application/json"
    )
    log.warning(f"Quarantined {table} → quarantine/{table}/day={day}/")
