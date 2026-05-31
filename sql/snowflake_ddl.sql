-- ============================================================
-- SENTINEL DATA PLATFORM — DDL
-- ============================================================

CREATE DATABASE IF NOT EXISTS SENTINEL;

CREATE SCHEMA IF NOT EXISTS SENTINEL.STAGING;
CREATE SCHEMA IF NOT EXISTS SENTINEL.WAREHOUSE;

-- ============================================================
-- WAREHOUSE TABLES
-- ============================================================

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.DIM_CUSTOMER (
    customer_id     VARCHAR         NOT NULL PRIMARY KEY,
    first_name      VARCHAR         NOT NULL,
    last_name       VARCHAR         NOT NULL,
    dob             DATE,
    email           VARCHAR         NOT NULL,
    phone           VARCHAR,
    address         VARCHAR,
    city            VARCHAR,
    state           VARCHAR(2),
    zip_code        VARCHAR(10),
    created_at      TIMESTAMP_TZ
);

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.DIM_AGENT (
    agent_id        VARCHAR         NOT NULL PRIMARY KEY,
    agent_name      VARCHAR         NOT NULL,
    territory       VARCHAR,
    hire_date       DATE,
    license_number  VARCHAR
);

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.DIM_POLICY (
    policy_id       VARCHAR         NOT NULL PRIMARY KEY,
    customer_id     VARCHAR         NOT NULL,
    agent_id        VARCHAR         NOT NULL,
    policy_number   VARCHAR,
    coverage_type   VARCHAR,
    start_date      DATE,
    end_date        DATE,
    premium_amount  DECIMAL(18,2),
    status          VARCHAR,
    created_at      TIMESTAMP_TZ,
    FOREIGN KEY (customer_id) REFERENCES SENTINEL.WAREHOUSE.DIM_CUSTOMER(customer_id),
    FOREIGN KEY (agent_id)    REFERENCES SENTINEL.WAREHOUSE.DIM_AGENT(agent_id)
);

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.DIM_COVERAGE (
    coverage_id     VARCHAR         NOT NULL PRIMARY KEY,
    policy_id       VARCHAR         NOT NULL,
    coverage_code   VARCHAR,
    coverage_limit  INT,
    deductible      INT,
    FOREIGN KEY (policy_id) REFERENCES SENTINEL.WAREHOUSE.DIM_POLICY(policy_id)
);

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.CLAIMS_FACT (
    claim_id        VARCHAR         NOT NULL PRIMARY KEY,
    policy_id       VARCHAR         NOT NULL,
    customer_id     VARCHAR         NOT NULL,
    incident_date   DATE,
    report_date     DATE,
    incident_zip    VARCHAR(10),
    city            VARCHAR,
    state           VARCHAR(2),
    incident_type   VARCHAR,
    description     VARCHAR,
    claim_status    VARCHAR,
    claim_amount    DECIMAL(18,2),
    approved_amount DECIMAL(18,2),
    created_at      TIMESTAMP_TZ,
    FOREIGN KEY (policy_id)   REFERENCES SENTINEL.WAREHOUSE.DIM_POLICY(policy_id),
    FOREIGN KEY (customer_id) REFERENCES SENTINEL.WAREHOUSE.DIM_CUSTOMER(customer_id)
);

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.PAYMENTS (
    payment_id      VARCHAR         NOT NULL PRIMARY KEY,
    claim_id        VARCHAR         NOT NULL,
    payment_amount  DECIMAL(18,2),
    payment_type    VARCHAR,
    adjuster_id     VARCHAR,
    payment_date    TIMESTAMP_TZ,
    FOREIGN KEY (claim_id) REFERENCES SENTINEL.WAREHOUSE.CLAIMS_FACT(claim_id)
);

CREATE TABLE IF NOT EXISTS SENTINEL.WAREHOUSE.WEATHER_DAILY (
    weather_date        DATE            NOT NULL,
    zip_code            VARCHAR(10)     NOT NULL,
    city                VARCHAR,
    state               VARCHAR(2),
    precipitation_mm    DECIMAL(8,2),
    max_wind_kmh        DECIMAL(8,2),
    max_temp_c          DECIMAL(5,2),
    min_temp_c          DECIMAL(5,2),
    weather_code        INT,
    severity            VARCHAR,
    PRIMARY KEY (weather_date, zip_code)
);

-- ============================================================
-- STAGING TABLES (mirror of warehouse, no constraints)
-- ============================================================

CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.DIM_CUSTOMER    LIKE SENTINEL.WAREHOUSE.DIM_CUSTOMER;
CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.DIM_AGENT       LIKE SENTINEL.WAREHOUSE.DIM_AGENT;
CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.DIM_POLICY      LIKE SENTINEL.WAREHOUSE.DIM_POLICY;
CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.DIM_COVERAGE    LIKE SENTINEL.WAREHOUSE.DIM_COVERAGE;
CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.CLAIMS_FACT     LIKE SENTINEL.WAREHOUSE.CLAIMS_FACT;
CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.PAYMENTS        LIKE SENTINEL.WAREHOUSE.PAYMENTS;
CREATE TABLE IF NOT EXISTS SENTINEL.STAGING.WEATHER_DAILY   LIKE SENTINEL.WAREHOUSE.WEATHER_DAILY;