SCHEMAS = {
    "customers": {
        "expected_columns":  [
            "customer_id", "first_name", "last_name", "dob",
            "email", "phone", "address", "city", "state",
            "zip_code", "created_at"
        ],
        "required_non_null": ["customer_id", "email"],
        "expected_dtypes":   {
            "customer_id": "string",
            "zip_code":    "Int64",
            "created_at":  "datetime64[ns, UTC]",
        }
    },
    "agents": {
        "expected_columns":  [
            "agent_id", "agent_name", "territory",
            "hire_date", "license_number"
        ],
        "required_non_null": ["agent_id"],
        "expected_dtypes":   {
            "agent_id": "string"
        }
    },
    "policies": {
        "expected_columns":  [
            "policy_id", "customer_id", "agent_id", "policy_number",
            "coverage_type", "start_date", "end_date",
            "premium_amount", "status", "created_at"
        ],
        "required_non_null": ["policy_id", "customer_id", "agent_id"],
        "expected_dtypes":   {
            "policy_id":      "string",
            "premium_amount": "float64",
            "created_at":     "datetime64[ns, UTC]"
        }
    },
    "coverages": {
        "expected_columns":  [
            "coverage_id", "policy_id", "coverage_code",
            "coverage_limit", "deductible"
        ],
        "required_non_null": ["coverage_id", "policy_id"],
        "expected_dtypes":   {
            "coverage_id":    "string",
            "coverage_limit": "Int64",
            "deductible":     "Int64"
        }
    },
    "billing": {
        "expected_columns":  [
            "transaction_id", "policy_id", "customer_id",
            "transaction_date", "transaction_type",
            "amount", "payment_method", "status"
        ],
        "required_non_null": ["transaction_id", "policy_id", "customer_id"],
        "expected_dtypes":   {
            "transaction_id": "string",
            "amount":         "float64"
        }
    },
    "weather": {
        "expected_columns":  [
            "weather_date", "zip_code", "city", "state",
            "precipitation_mm", "max_wind_kmh", "max_temp_c",
            "min_temp_c", "weather_code", "severity"
        ],
        "required_non_null": ["weather_date", "zip_code"],
        "expected_dtypes":   {
            "zip_code":        "Int64",
            "precipitation_mm": "float64",
            "weather_code":    "Int64"
        }
    }
}
