import logging
import snowflake.connector
from config.settings import (
    SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD,
    SNOWFLAKE_WAREHOUSE, SNOWFLAKE_DATABASE
)

log = logging.getLogger(__name__)


def get_connection():
    return snowflake.connector.connect(
        account=SNOWFLAKE_ACCOUNT,
        user=SNOWFLAKE_USER,
        password=SNOWFLAKE_PASSWORD,
        warehouse=SNOWFLAKE_WAREHOUSE,
        database=SNOWFLAKE_DATABASE
    )


def copy_into_staging(cursor, table: str, s3_path: str):
    """Load parquet file from S3 into staging table."""
    cursor.execute(f"TRUNCATE TABLE STAGING.{table}")
    cursor.execute(f"""
        COPY INTO STAGING.{table}
        FROM '@STAGING.S3_PROCESSED_STAGE/{s3_path}'
        FILE_FORMAT = (TYPE = PARQUET)
        MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
        PURGE = FALSE
    """)
    log.info(f"Copied {table} into staging")


MERGE_STATEMENTS = {
    "DIM_CUSTOMER": """
        MERGE INTO WAREHOUSE.DIM_CUSTOMER t
        USING STAGING.DIM_CUSTOMER s ON t.customer_id = s.customer_id
        WHEN MATCHED THEN UPDATE SET
            first_name = s.first_name, last_name  = s.last_name,
            dob        = s.dob,        email      = s.email,
            phone      = s.phone,      address    = s.address,
            city       = s.city,       state      = s.state,
            zip_code   = s.zip_code,   created_at = s.created_at
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.customer_id, s.first_name, s.last_name, s.dob,
            s.email, s.phone, s.address, s.city, s.state,
            s.zip_code, s.created_at
        )
    """,
    "DIM_AGENT": """
        MERGE INTO WAREHOUSE.DIM_AGENT t
        USING STAGING.DIM_AGENT s ON t.agent_id = s.agent_id
        WHEN MATCHED THEN UPDATE SET
            agent_name     = s.agent_name,
            territory      = s.territory,
            hire_date      = s.hire_date,
            license_number = s.license_number
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.agent_id, s.agent_name, s.territory,
            s.hire_date, s.license_number
        )
    """,
    "DIM_POLICY": """
        MERGE INTO WAREHOUSE.DIM_POLICY t
        USING STAGING.DIM_POLICY s ON t.policy_id = s.policy_id
        WHEN MATCHED THEN UPDATE SET
            customer_id    = s.customer_id, agent_id      = s.agent_id,
            policy_number  = s.policy_number, coverage_type = s.coverage_type,
            start_date     = s.start_date,  end_date      = s.end_date,
            premium_amount = s.premium_amount, status      = s.status,
            created_at     = s.created_at
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.policy_id, s.customer_id, s.agent_id, s.policy_number,
            s.coverage_type, s.start_date, s.end_date,
            s.premium_amount, s.status, s.created_at
        )
    """,
    "DIM_COVERAGE": """
        MERGE INTO WAREHOUSE.DIM_COVERAGE t
        USING STAGING.DIM_COVERAGE s ON t.coverage_id = s.coverage_id
        WHEN MATCHED THEN UPDATE SET
            policy_id      = s.policy_id,
            coverage_code  = s.coverage_code,
            coverage_limit = s.coverage_limit,
            deductible     = s.deductible
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.coverage_id, s.policy_id, s.coverage_code,
            s.coverage_limit, s.deductible
        )
    """,
    "CLAIMS_FACT": """
        MERGE INTO WAREHOUSE.CLAIMS_FACT t
        USING STAGING.CLAIMS_FACT s ON t.claim_id = s.claim_id
        WHEN MATCHED THEN UPDATE SET
            policy_id      = s.policy_id,   customer_id   = s.customer_id,
            incident_date  = s.incident_date, report_date = s.report_date,
            incident_zip   = s.incident_zip, city         = s.city,
            state          = s.state,        incident_type = s.incident_type,
            description    = s.description,  claim_status  = s.claim_status,
            claim_amount   = s.claim_amount, approved_amount = s.approved_amount,
            created_at     = s.created_at
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.claim_id, s.policy_id, s.customer_id, s.incident_date,
            s.report_date, s.incident_zip, s.city, s.state,
            s.incident_type, s.description, s.claim_status,
            s.claim_amount, s.approved_amount, s.created_at
        )
    """,
    "PAYMENTS": """
        MERGE INTO WAREHOUSE.PAYMENTS t
        USING STAGING.PAYMENTS s ON t.payment_id = s.payment_id
        WHEN MATCHED THEN UPDATE SET
            claim_id       = s.claim_id,
            payment_amount = s.payment_amount,
            payment_type   = s.payment_type,
            adjuster_id    = s.adjuster_id,
            payment_date   = s.payment_date
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.payment_id, s.claim_id, s.payment_amount,
            s.payment_type, s.adjuster_id, s.payment_date
        )
    """,
    "WEATHER_DAILY": """
        MERGE INTO WAREHOUSE.WEATHER_DAILY t
        USING STAGING.WEATHER_DAILY s
            ON t.weather_date = s.weather_date AND t.zip_code = s.zip_code
        WHEN MATCHED THEN UPDATE SET
            city             = s.city,
            state            = s.state,
            precipitation_mm = s.precipitation_mm,
            max_wind_kmh     = s.max_wind_kmh,
            max_temp_c       = s.max_temp_c,
            min_temp_c       = s.min_temp_c,
            weather_code     = s.weather_code,
            severity         = s.severity
        WHEN NOT MATCHED THEN INSERT VALUES (
            s.weather_date, s.zip_code, s.city, s.state,
            s.precipitation_mm, s.max_wind_kmh, s.max_temp_c,
            s.min_temp_c, s.weather_code, s.severity
        )
    """
}

# Map table name to S3 path prefix
S3_PATHS = {
    "DIM_CUSTOMER":  "dim_customers/",
    "DIM_AGENT":     "dim_agents/",
    "DIM_POLICY":    "dim_policies/",
    "DIM_COVERAGE":  "dim_coverages/",
    "CLAIMS_FACT":   "claims_fact/",
    "PAYMENTS":      "payments/",
    "WEATHER_DAILY": "weather_daily/",
}


def load_to_snowflake():
    """Copy all tables from S3 into staging then merge into warehouse."""
    conn = get_connection()
    cursor = conn.cursor()

    try:
        for table, s3_path in S3_PATHS.items():
            log.info(f"Loading {table}...")
            copy_into_staging(cursor, table, s3_path)
            cursor.execute(MERGE_STATEMENTS[table])
            log.info(f"Merged {table} → WAREHOUSE")

        conn.commit()
        log.info("All tables loaded successfully")

    except Exception as e:
        conn.rollback()
        log.exception(f"Load failed: {e}")
        raise

    finally:
        cursor.close()
        conn.close()
