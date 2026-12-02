# Day 37 - Application Deployment

## Objective

Integrate the existing Streamlit dashboard with
the configured incident investigation pipeline
and secure local or S3 report persistence.

## Baseline

- Day 36 commit: 9ff7191
- Baseline tests: 1591 passing
- Python: 3.12.16
- Platform: macOS ARM64
- Streamlit: 1.67.0

## Implementation

### Dashboard service

Created app/dashboard_service.py.

Responsibilities:

- Load validated application configuration.
- Validate incident identifiers.
- Route incident investigation requests.
- Create AWS clients only after explicit approval.
- Browse and retrieve local or cloud reports.
- Redact recognized sensitive display content.

### Dashboard

Upgraded dashboard.py to use the routed pipeline.

Features:

- Local and hybrid execution modes.
- Incident submission form.
- Investigation and persistence status.
- Evidence count and evidence source.
- Root cause hypothesis.
- Supporting evidence.
- Recommendations and confidence.
- Uncertainty disclosure.
- Report history and retrieval.
- Generic user-facing exception messages.
- Explicit cloud action approval.

### Deployment configuration

Created .streamlit/config.toml.

- Address: 127.0.0.1
- Port: 8501
- Headless execution enabled.
- CORS protection enabled.
- XSRF protection enabled.
- Usage telemetry disabled.

Created scripts/start_opspilot.sh.

The script locates the project directory,
checks the virtual environment, defaults to
local mode and starts Streamlit.

## Architecture

    Streamlit dashboard
            |
    Dashboard service
            |
    Validated configuration
            |
    Routed incident manager
            |
    Evidence collection
            |
    Evidence security
            |
    Local AI investigation
            |
    Storage router
       /          |
    Local JSON   Amazon S3

## Verification results

- New dashboard tests: 17 passed.
- Full regression: 1608 passed.
- Regression runtime: 1.48 seconds.
- HTTP health endpoint: 200 OK.
- Temporary server stopped successfully.
- Dependency validation: passed.
- Git diff validation: passed.
- No new AWS resources provisioned.
- No additional packages required.

## Local deployment instructions

From the project root:

    source .venv/bin/activate
    OPSPILOT_MODE=local bash scripts/start_opspilot.sh

Open:

    http://localhost:8501

Stop using Ctrl+C.

## Cost safeguards

- Local mode is the default.
- No automatic AWS report refresh.
- Explicit approval required for hybrid actions.
- Bounded cloud listing requests.
- No paid AWS plan upgrade.
- No additional cloud infrastructure created.

## Known limitations

- Live AWS integration remains unverified.
- Actual IAM enforcement remains unverified.
- Public cloud hosting is not deployed.
- Docker is not installed or configured.
- Dashboard has no production authentication.
- Localhost binding is not a complete security system.
- Cloud approval is not a hard spending limit.
- Redaction does not guarantee detection of all secrets.
- Automated dashboard tests use mocked backend operations.
- HTTP health checks do not verify live AI inference.
- Legacy local report compatibility requires real-data validation.
- Existing overview metrics were replaced by report history.
- Environment mode is selected at startup, not by a UI switch.
- AI recommendations require human verification.

## Next milestone

Day 38: Monitoring and observability.
