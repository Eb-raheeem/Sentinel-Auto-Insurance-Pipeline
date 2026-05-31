import logging
import pandas as pd
import boto3
import awswrangler as wr
from datetime import datetime, timezone

from config.settings import AWS_REGION, S3_BUCKET_LANDING, S3_BUCKET_PROCESSED

log = logging.getLogger(__name__)
session = boto3.Session(region_name=AWS_REGION)
ingestion_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")


def read(source: str, table: str) -> pd.DataFrame:
    path = f"s3://{S3_BUCKET_LANDING}/source={source}/table={table}/"
    return wr.s3.read_parquet(path, dataset=True, boto3_session=session)


def write(df: pd.DataFrame, table: str) -> None:
    path = f"s3://{S3_BUCKET_PROCESSED}/{table}/day={ingestion_date}/{table}.parquet"
    wr.s3.to_parquet(df=df, path=path, compression="snappy",
                     boto3_session=session)
    log.info(f"Written {table} → {path}")


def transform_customers():
    df = read("policy_admin", "customers")
    df = df.drop_duplicates(subset=["customer_id"])
    df["dob"] = pd.to_datetime(df["dob"]).dt.date
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["state"] = df["state"].str.upper()
    df["zip_code"] = df["zip_code"].astype(str).str.zfill(5)
    write(df, "dim_customers")


def transform_agents():
    df = read("policy_admin", "agents")
    df = df.drop_duplicates(subset=["agent_id"])
    df["hire_date"] = pd.to_datetime(df["hire_date"]).dt.date
    df["territory"] = df["territory"].str.strip()
    write(df, "dim_agents")


def transform_policies():
    df = read("policy_admin", "policies")
    df = df.drop_duplicates(subset=["policy_id"])
    df["start_date"] = pd.to_datetime(df["start_date"]).dt.date
    df["end_date"] = pd.to_datetime(df["end_date"]).dt.date
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["premium_amount"] = df["premium_amount"].round(2)
    df["coverage_type"] = df["coverage_type"].str.strip()
    df["status"] = df["status"].str.strip()
    write(df, "dim_policies")


def transform_coverages():
    df = read("policy_admin", "coverages")
    df = df.drop_duplicates(subset=["coverage_id"])
    df["coverage_code"] = df["coverage_code"].str.upper().str.strip()
    write(df, "dim_coverages")


def transform_weather():
    path = f"s3://{S3_BUCKET_LANDING}/source=weather_api/"
    df = wr.s3.read_parquet(path, dataset=True, boto3_session=session)
    df = df.drop_duplicates(subset=["weather_date", "zip_code"])
    df["weather_date"] = pd.to_datetime(df["weather_date"]).dt.date
    df["zip_code"] = df["zip_code"].astype(str).str.zfill(5)
    df["state"] = df["state"].str.upper()
    write(df, "weather_daily")
