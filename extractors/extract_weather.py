import logging
import boto3
import awswrangler as wr
import pandas as pd
from config.settings import AWS_REGION, S3_BUCKET_LANDING

log = logging.getLogger(__name__)


def weather_to_s3(file_path: str, source_system: str = "weather_api"):
    """Read weather CSV from local machine and write partitioned parquet to S3 landing zone."""
    try:
        df = pd.read_csv(file_path)
        log.info(f"Read {len(df)} rows from {file_path}")

        for date, group in df.groupby("weather_date"):
            path = f"s3://{S3_BUCKET_LANDING}/source={source_system}/day={date}/weather.parquet"
            wr.s3.to_parquet(df=group, path=path, compression="snappy",
                             boto3_session=boto3.Session(region_name=AWS_REGION))
            log.info(f"day={date} → {len(group)} rows written")

    except Exception as e:
        log.exception(f"weather_to_s3 failed: {e}")
        raise
