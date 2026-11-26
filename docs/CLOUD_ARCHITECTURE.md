# OpsPilot - Cloud Architecture Blueprint

## 1. Objective

Extend OpsPilot with AWS cloud services while preserving
existing local functionality and local AI inference.

## 2. Architecture Strategy

Use a hybrid cloud architecture initially.

AWS provides log collection and report storage.
The local machine performs AI inference using Ollama.

## 3. Planned AWS Services

- CloudWatch Logs: Application log retrieval.
- Amazon S3: Incident report storage.
- IAM: Authentication and authorization.
- AWS Budgets: Cost monitoring and alerts.
- AWS CLI: Cloud environment management.
- Boto3: Python SDK for AWS integration.

## 4. Proposed Processing Workflow

Streamlit Dashboard
    |
Incident Manager
    |
Configurable Log Source
    |
    +-- Local File
    |
    +-- AWS CloudWatch Logs
    |
Evidence Collection
    |
Intelligent AI Model Routing
    |
Local Ollama Inference
    |
Response Validation
    |
Configurable Report Storage
    |
    +-- Local JSON
    |
    +-- Amazon S3

## 5. Proposed Application Modules

| Module | Responsibility |
|---|---|
| app/config.py | Application configuration |
| app/cloudwatch_tools.py | Cloud log retrieval |
| app/s3_storage.py | Cloud report storage |
| app/log_tools.py | Existing local log retrieval |
| app/report_storage.py | Existing local report storage |
| app/incident_manager.py | Workflow orchestration |

The new modules are proposed and not yet implemented.

## 6. Backward Compatibility

- Local mode remains the default.
- Existing local reports remain accessible.
- Existing local log collection remains supported.
- Existing AI validation remains unchanged.
- Existing tests must continue passing.
- Local mode must not require AWS credentials.

## 7. Security Requirements

- Never hardcode AWS credentials.
- Never commit secrets to Git.
- Use the AWS SDK credential provider chain.
- Apply least-privilege IAM permissions.
- Keep S3 buckets private.
- Use encrypted network connections.
- Avoid storing sensitive information unnecessarily.
- Validate incident identifiers before storage.
- Treat collected log content as untrusted data.

## 8. Reliability Requirements

- Handle missing AWS credentials.
- Handle insufficient IAM permissions.
- Handle unavailable cloud services.
- Handle empty log results.
- Handle paginated cloud responses.
- Configure bounded retries and timeouts.
- Preserve duplicate report protection.
- Avoid silently switching data sources after failures.

## 9. Cost Management

- Verify account-specific AWS free-tier eligibility.
- Configure budget alerts before provisioning.
- Limit log collection time windows.
- Limit retrieved log volume.
- Configure appropriate log retention.
- Avoid unnecessary compute instances.
- Continue using local AI models initially.
- Remove unused cloud resources.

Budget alerts do not guarantee a hard spending limit.

## 10. Testing Strategy

- Preserve the existing 232-test regression baseline.
- Mock AWS SDK responses during automated testing.
- Test successful cloud operations.
- Test permission and credential failures.
- Test empty and malformed responses.
- Test pagination and service errors.
- Perform controlled live AWS integration tests later.

## 11. Current Limitations

- AWS CLI is not installed.
- Boto3 is not installed.
- AWS account eligibility has not been verified.
- Cloud integrations are not implemented.
- Cloud deployment is pending.
- Local AI inference requires the Ollama service.
- Intelligent routing is not exposed through the dashboard.

## 12. Architecture Status

Status: Proposed blueprint.

No AWS resources have been provisioned by this step.
