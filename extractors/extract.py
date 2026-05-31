import logging
import io
import boto3
import awswrangler as wr
import pandas as pd
from botocore.exceptions import ClientError
from datetime import datetime, timezone
from sqlalchemy import create_engine
from google.oauth2 import service_account
from googleapiclient.discovery import build

from config.settings import (
    DATABASE_URL,
    AWS_REGION,
    S3_BUCKET_LANDING,
    GOOGLE_SERVICE_ACCOUNT
)

log = logging.getLogger(__name__)


# ── Supabase ──────────────────────────────────────────────────────────────────
# Policy Admin tables ------------------------

def supabase_to_s3(table_name: str, source_system: str = "policy_admin"):
    """Extract table from Supabase and write to S3 landing zone."""
    try:
        ingestion_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        session = boto3.Session(region_name=AWS_REGION)

        log.info(f"Extracting {table_name} from Supabase")
        df = pd.read_sql(
            f"SELECT * FROM {table_name}", create_engine(DATABASE_URL))

        if df.empty:
            log.warning(f"No records found in {table_name}")
            return

        df["ingestion_date"] = ingestion_date
        df["source_system"] = source_system

        path = f"s3://{S3_BUCKET_LANDING}/source={source_system}/table={table_name}/day={ingestion_date}/{table_name}.parquet"

        wr.s3.to_parquet(
            df=df,
            path=path,
            dataset=True,
            mode="append",
            compression="snappy",
            boto3_session=session
        )
        log.info(f"Successfully landed {table_name} → {path}")

    except Exception as e:
        log.exception(f"Failed to extract {table_name}: {e}")
        raise


# ── Google Drive ──────────────────────────────────────────────────────────────
# Claims Management JSON files ------------------------

def json_to_s3(folder_id: str, source_system: str = "claims_mgmt"):
    """Stream JSON files from Google Drive directly to S3 landing zone."""
    try:
        creds = service_account.Credentials.from_service_account_file(
            GOOGLE_SERVICE_ACCOUNT,
            scopes=["https://www.googleapis.com/auth/drive.readonly"]
        )
        drive = build("drive", "v3", credentials=creds)
        s3 = boto3.client("s3", region_name=AWS_REGION)

        # Get all day= subfolders
        day_folders = drive.files().list(
            q=f"'{folder_id}' in parents and mimeType='application/vnd.google-apps.folder'",
            fields="files(id, name)"
        ).execute().get("files", [])

        for day_folder in day_folders:
            uploaded = 0

            # Get all JSON files in this day folder
            files = drive.files().list(
                q=f"'{day_folder['id']}' in parents and mimeType='application/json'",
                fields="files(id, name)"
            ).execute().get("files", [])

            for f in files:
                s3_key = f"source={source_system}/{day_folder['name']}/{f['name']}"

                try:
                    s3.head_object(Bucket=S3_BUCKET_LANDING, Key=s3_key)
                    log.info(f"Skipping {f['name']} — already exists")
                    continue
                except ClientError:
                    pass

                # Stream directly from Drive to S3
                content = drive.files().get_media(fileId=f["id"]).execute()
                s3.put_object(Bucket=S3_BUCKET_LANDING,
                              Key=s3_key, Body=content)
                uploaded += 1

            log.info(f"{day_folder['name']} → {uploaded} files uploaded")

    except Exception as e:
        log.exception(f"drive_to_s3 failed: {e}")
        raise

# Billing CSV file ------------------------


def csv_to_s3(folder_id: str, source_system: str = "billing"):
    """Download billing.csv from Google Drive, partition by transaction_date and write to S3."""
    try:
        creds = service_account.Credentials.from_service_account_file(
            GOOGLE_SERVICE_ACCOUNT, scopes=[
                "https://www.googleapis.com/auth/drive.readonly"]
        )
        drive = build("drive", "v3", credentials=creds)

        files = drive.files().list(
            q=f"'{folder_id}' in parents and name='billing.csv'",
            fields="files(id, name)"
        ).execute().get("files", [])

        if not files:
            log.warning("billing.csv not found")
            return

        content = drive.files().get_media(fileId=files[0]["id"]).execute()
        df = pd.read_csv(io.BytesIO(content))
        log.info(f"Read {len(df)} rows from billing.csv")

        for date, group in df.groupby("transaction_date"):
            path = f"s3://{S3_BUCKET_LANDING}/source={source_system}/day={date}/billing.parquet"
            wr.s3.to_parquet(df=group, path=path, compression="snappy",
                             boto3_session=boto3.Session(region_name=AWS_REGION))
            log.info(f"day={date} → {len(group)} rows written")

    except Exception as e:
        log.exception(f"billing_to_s3 failed: {e}")
        raise
