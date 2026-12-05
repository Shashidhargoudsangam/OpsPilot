# OpsPilot

### AI-Powered Cloud Incident Response Agent

![Python](https://img.shields.io/badge/Python-3.12-blue)
![AWS](https://img.shields.io/badge/AWS-Hybrid-orange)
![Ollama](https://img.shields.io/badge/AI-Ollama-purple)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-red)
![Tests](https://img.shields.io/badge/Tests-1684-success)
![Coverage](https://img.shields.io/badge/Coverage-97%25-success)
![License](https://img.shields.io/badge/License-MIT-blue)

OpsPilot is an AI-powered incident investigation application
that analyzes operational logs, collects relevant evidence,
generates root cause hypotheses and recovery recommendations,
and securely stores structured incident reports.

Developed through a structured 40-day engineering project,
OpsPilot combines Python, cloud engineering, local AI,
automated testing, monitoring and security.

## Problem Statement

Operations engineers must analyze logs and correlate evidence
when applications fail. OpsPilot assists this investigation
through evidence-based AI recommendations.

It is an advisory system, not an autonomous remediation tool.

## Features

- Structured incident submission and validation.
- Local log analysis and AWS CloudWatch integration.
- Local AI inference using Ollama.
- Llama 3.2 and Qwen3 model routing and fallback.
- Evidence-based root cause hypotheses.
- Recovery recommendations and uncertainty reporting.
- Local JSON and Amazon S3 report storage.
- Report history and retrieval.
- Sensitive information redaction.
- Operational monitoring and latency metrics.
- Local system health checks.
- Automated regression and security testing.

## System Architecture

```mermaid
flowchart TD
    U[Operations Engineer] --> UI[Streamlit Dashboard]
    UI --> DS[Dashboard Service]
    DS --> IM[Incident Manager]
    IM --> ER[Evidence Router]
    ER -->|Local| LL[Local Logs]
    ER -->|Hybrid| CW[AWS CloudWatch]
    LL --> ES[Evidence Security]
    CW --> ES
    ES --> AI[AI Investigation Engine]
    AI --> MR[Model Router]
    MR --> OL[Local Ollama]
    OL --> VR[Validated Investigation]
    VR --> SR[Storage Router]
    SR -->|Local| JS[Local JSON]
    SR -->|Hybrid| S3[Amazon S3]
    DS --> OBS[Observability]
    OBS --> UI
```

## Application Screenshots

Actual screenshots from the verified local demonstration.

### Dashboard

![Dashboard](assets/dashboard.png)

### AI Investigation

![AI Investigation](assets/ai-investigation.png)

### Report Retrieval

![Report Retrieval](assets/report-retrieval.png)

### System Monitoring

![System Monitoring](assets/monitoring.png)

## Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python 3.12 |
| Dashboard | Streamlit |
| Validation | Pydantic |
| AI Runtime | Ollama |
| AI Models | Llama 3.2 and Qwen3 |
| Cloud SDK | Boto3 |
| Cloud Logging | AWS CloudWatch |
| Cloud Storage | Amazon S3 |
| Testing | Pytest and pytest-cov |
| Version Control | Git and GitHub |

## Quick Start

Prerequisites: Python 3.12, Git and Ollama.

    git clone https://github.com/Shashidhargoudsangam/OpsPilot.git
    cd OpsPilot
    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    ollama pull llama3.2:3b
    ollama pull qwen3:latest

Ensure Ollama is running.

    OPSPILOT_MODE=local OPSPILOT_ROUTING_MODE=fast bash scripts/start_opspilot.sh

Open http://127.0.0.1:8501.

Local mode does not require AWS credentials.

## Example Incident

- Incident ID: INC-DEMO-001
- Service: payment-service
- Severity: high
- Summary: Database connection timeouts causing payment failures.

## Verified Results

Validation date: December 5, 2026.

| Metric | Result |
|---|---|
| Automated tests | 1,684 passed |
| Application coverage | 97% |
| Known dependency vulnerabilities | 0 found in Day 39 audit |
| Final live investigation | Completed |
| Evidence collected | 4 |
| Supporting evidence | 3 |
| Recommendations | 5 |
| Report persistence and retrieval | Passed |
| Localhost network binding | Passed |
| Runtime file permissions | Passed |

Two retained live investigations completed successfully.
Average latency was 55.10 seconds.
P95 latency was 57.42 seconds.

These are limited demonstration measurements,
not AI accuracy or production performance guarantees.

## Automated Testing

    python -m pip install -r requirements-dev.txt
    python -m pip check
    python -m pytest --cov=app --cov-branch --cov-report=term-missing -q

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Installation](docs/INSTALLATION_GUIDE.md)
- [Deployment](docs/DEPLOYMENT_GUIDE.md)
- [Technical Reference](docs/TECHNICAL_REFERENCE.md)
- [Testing Report](docs/TESTING_REPORT.md)
- [Security](docs/SECURITY.md)
- [Learning Journey](docs/LEARNING_JOURNEY.md)
- [Interview Preparation](docs/INTERVIEW_PREPARATION.md)
- [Debugging Journal](docs/DEBUGGING_JOURNAL.md)
- [Project Demonstration](docs/PROJECT_DEMONSTRATION.md)
- [Resume Project](docs/RESUME_PROJECT.md)
- [Final Release Report](docs/DAY40_FINAL_RELEASE.md)

## Limitations

- Local execution and local AI inference are live verified.
- AWS integrations are implemented and mock-tested.
- Live cloud investigation and IAM enforcement remain unverified.
- The dashboard is intended for trusted localhost use.
- Production authentication is not implemented.
- AI recommendations require human verification.
- Pattern-based redaction cannot guarantee removal of all secrets.
- Cloud usage can incur charges.
- No hard AWS spending cap is enforced.

## Author

Shashidhar Goud Sangam

B.Tech - Computer Science and Engineering (Data Science)

## License

[MIT License](LICENSE)
