# Snowflake S3 Integration Setup

This document describes the one-time setup required to connect Snowflake
to the S3 processed bucket via a Storage Integration.

---

## Overview

S3 (sentinel-processed) → Storage Integration → External Stage → COPY INTO

---

## Step 1 — Create IAM Policy in AWS

Go to **AWS Console → IAM → Policies → Create Policy**.

Use this JSON and name it `sentinel-snowflake-s3-policy`:

    {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "s3:PutObject",
                    "s3:GetObject",
                    "s3:GetObjectVersion",
                    "s3:DeleteObject",
                    "s3:DeleteObjectVersion"
                ],
                "Resource": "arn:aws:s3:::sentinel-processed/*"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "s3:ListBucket",
                    "s3:GetBucketLocation"
                ],
                "Resource": "arn:aws:s3:::sentinel-processed",
                "Condition": {
                    "StringLike": {
                        "s3:prefix": ["*"]
                    }
                }
            }
        ]
    }

---

## Step 2 — Create IAM Role in AWS

Go to **AWS Console → IAM → Roles → Create Role**.

- Trusted entity → AWS Account
- Check Require external ID
- Enter placeholder external ID: 0000 (updated in Step 5)
- Attach policy: sentinel-snowflake-s3-policy
- Name the role: Snowflake_Sentinel

Note down the Role ARN:

    arn:aws:iam::<account-id>:role/Snowflake_Sentinel

---

## Step 3 — Create Storage Integration in Snowflake

Run in Snowflake worksheet:

    CREATE STORAGE INTEGRATION sentinel_s3_integration
        TYPE                      = EXTERNAL_STAGE
        STORAGE_PROVIDER          = 'S3'
        ENABLED                   = TRUE
        STORAGE_AWS_ROLE_ARN      = 'arn:aws:iam::<account-id>:role/Snowflake_Sentinel'
        STORAGE_ALLOWED_LOCATIONS = ('s3://sentinel-processed/');

---

## Step 4 — Retrieve Snowflake IAM User

Run in Snowflake worksheet:

    DESC INTEGRATION sentinel_s3_integration;

Note down:
- STORAGE_AWS_IAM_USER_ARN — e.g arn:aws:iam::123456789:user/snow-user
- STORAGE_AWS_EXTERNAL_ID — e.g ABC123_SFCRole=...

---

## Step 5 — Update IAM Role Trust Policy in AWS

Go to **AWS Console → IAM → Roles → Snowflake_Sentinel → Trust relationships → Edit**.

Replace with:

    {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {
                    "AWS": "<STORAGE_AWS_IAM_USER_ARN>"
                },
                "Action": "sts:AssumeRole",
                "Condition": {
                    "StringEquals": {
                        "sts:ExternalId": "<STORAGE_AWS_EXTERNAL_ID>"
                    }
                }
            }
        ]
    }

Replace STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID with values from Step 4.

---

## Step 6 — Create External Stage in Snowflake

Run in Snowflake worksheet:

    CREATE STAGE IF NOT EXISTS SENTINEL.STAGING.S3_PROCESSED_STAGE
        STORAGE_INTEGRATION = sentinel_s3_integration
        URL                 = 's3://sentinel-processed/'
        FILE_FORMAT         = (TYPE = PARQUET);

Verify the stage can see your files:

    LIST @SENTINEL.STAGING.S3_PROCESSED_STAGE;

---

## Summary

| Component           | Name                              |
|---------------------|-----------------------------------|
| IAM Policy          | sentinel-snowflake-s3-policy      |
| IAM Role            | Snowflake_Sentinel                |
| Storage Integration | sentinel_s3_integration           |
| External Stage      | SENTINEL.STAGING.S3_PROCESSED_STAGE |
| S3 Bucket           | sentinel-processed                |