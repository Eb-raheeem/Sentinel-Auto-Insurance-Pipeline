import json
import logging
import pandas as pd
import awswrangler as wr
import boto3
from datetime import datetime, timezone

from config.settings import AWS_REGION, S3_BUCKET_LANDING, S3_BUCKET_PROCESSED

log = logging.getLogger(__name__)
session = boto3.Session(region_name=AWS_REGION)
day = datetime.now(timezone.utc).strftime("%Y-%m-%d")


def read_claims() -> list:
    """Read all claim JSON files from S3 landing."""
    s3 = boto3.client("s3", region_name=AWS_REGION)
    objects = s3.list_objects_v2(
        Bucket=S3_BUCKET_LANDING, Prefix="source=claims_mgmt/")
    claims = [
        json.loads(s3.get_object(Bucket=S3_BUCKET_LANDING,
                   Key=obj["Key"])["Body"].read())
        for obj in objects.get("Contents", [])
        if obj["Key"].endswith(".json")
    ]
    log.info(f"Read {len(claims)} claims from S3")
    return claims


def transform(claims: list) -> tuple:
    """Flatten claims into claims_fact and payments DataFrames."""

    # Flatten claims_fact
    claims_df = pd.json_normalize(claims, max_level=1).drop(columns=["events"])
    claims_df.columns = claims_df.columns.str.replace(
        "incident_location.", "", regex=False)
    claims_df = claims_df.drop_duplicates(subset=["claim_id"])
    claims_df["incident_date"] = pd.to_datetime(
        claims_df["incident_date"]).dt.date
    claims_df["report_date"] = pd.to_datetime(claims_df["report_date"]).dt.date
    claims_df["created_at"] = pd.to_datetime(claims_df["created_at"], utc=True)
    claims_df["claim_amount"] = claims_df["claim_amount"].round(2)
    claims_df["approved_amount"] = claims_df["approved_amount"].round(2)

    # Extract payments
    rows = []
    for claim in claims:
        for i, event in enumerate(claim.get("events", []), start=1):
            if event["event_type"] != "Payment_Issued":
                continue
            rows.append({
                "payment_id":     f"{claim['claim_id']}-PAY-{i}",
                "claim_id":       claim["claim_id"],
                "payment_amount": round(event["payment_amount"], 2),
                "payment_type":   event["payment_type"],
                "adjuster_id":    event["adjuster_id"],
                "payment_date":   pd.to_datetime(event["timestamp"], utc=True),
            })

    payments_df = pd.DataFrame(rows).drop_duplicates(subset=["payment_id"])

    return claims_df, payments_df


def write(claims_df: pd.DataFrame, payments_df: pd.DataFrame):
    """Write claims_fact and payments to S3 processed zone."""
    for df, table in [(claims_df, "claims_fact"), (payments_df, "payments")]:
        path = f"s3://{S3_BUCKET_PROCESSED}/{table}/day={day}/{table}.parquet"
        wr.s3.to_parquet(df=df, path=path, compression="snappy",
                         boto3_session=session)
        log.info(f"Written {table} → {path}")


def transform_claims():
    """Orchestrates read → transform → write."""
    claims_df, payments_df = transform(read_claims())
    write(claims_df, payments_df)

    # Sanity check
    if payments_df["payment_amount"].sum() > claims_df["approved_amount"].sum():
        log.warning("Sanity check failed: total paid > total approved")
    else:
        log.info("Sanity check passed: total paid <= total approved")
