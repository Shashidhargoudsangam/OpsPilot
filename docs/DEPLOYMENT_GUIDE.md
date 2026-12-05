# Deployment Guide

## Local Deployment

    OPSPILOT_MODE=local bash scripts/start_opspilot.sh

The launcher restricts Streamlit to localhost and enables
CORS and XSRF protection.

## Network Verification on macOS

    lsof -nP -iTCP:8501 -sTCP:LISTEN

Expected binding: 127.0.0.1:8501.

## Hybrid Configuration

| Environment Variable | Purpose |
|---|---|
| OPSPILOT_MODE | local or hybrid |
| AWS_REGION | AWS service region |
| OPSPILOT_LOG_GROUP | CloudWatch log group |
| OPSPILOT_REPORT_BUCKET | S3 report bucket |
| OPSPILOT_ROUTING_MODE | legacy, auto, fast or deep |
| OPSPILOT_LOG_LOOKBACK_MINUTES | 1 to 1440 |
| OPSPILOT_MAX_LOG_EVENTS | 1 to 1000 |

Review .env.example and app/config.py.

Configuration is read from environment variables.
Do not assume automatic loading of .env files.

Use temporary AWS credentials and least-privilege permissions.
Review the existing AWS cost and security strategies.

## Production Limitations

Do not expose the current dashboard directly to the internet.

Authentication, authorization, TLS, stronger isolation and
additional operational security are required for production.

Live AWS integration and IAM enforcement remain unverified.
Cloud requests may incur charges.
