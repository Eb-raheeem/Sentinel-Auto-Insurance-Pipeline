import logging
from extractors.extract import supabase_to_s3, json_to_s3, csv_to_s3
from extractors.extract_weather import weather_to_s3
from config.settings import GDRIVE_JSON_FOLDER_ID, GDRIVE_CSV_FOLDER_ID

from transforms.transform_dims import (
    transform_customers,
    transform_agents,
    transform_policies,
    transform_coverages,
    transform_weather
)
from transforms.transform_claims import transform_claims
from loaders.load_warehouse import load_to_snowflake

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

# Stage 1 : Extract - Get raw data from sources and land in S3
POLICY_ADMIN_TABLES = ["customers", "agents", "policies", "coverages"]

if __name__ == "__main__":
    for table in POLICY_ADMIN_TABLES:
        supabase_to_s3(table_name=table)
        json_to_s3(folder_id=GDRIVE_JSON_FOLDER_ID)
        csv_to_s3(folder_id=GDRIVE_CSV_FOLDER_ID)
        weather_to_s3(file_path="data/meteo-weather.csv")


# Stage 2 : Transform - Read raw data from S3 landing, transform and write to S3 processed zone
transform_customers()
transform_agents()
transform_policies()
transform_coverages()
transform_weather()
transform_claims()

# Stage 3 : Load - Copy transformed data from S3 processed into Snowflake warehouse
load_to_snowflake()
