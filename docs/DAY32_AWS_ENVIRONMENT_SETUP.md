# Day 32 - AWS Environment Setup

## 1. Objective

Prepare and verify the AWS environment required for
OpsPilot's hybrid cloud architecture while maintaining
the zero-additional-expenditure objective.

## 2. Starting Baseline

- Previous checkpoint: c4d1e98
- Branch: main
- Existing tests: 261
- Application statement coverage: 100%
- AWS CLI and SDK were not installed.
- AWS connectivity was not configured.

## 3. Development Environment

| Component | Version |
|---|---|
| Device | MacBook Air M2 |
| Architecture | ARM64 |
| Python | 3.12.16 |
| AWS CLI | 2.42.4 |
| Boto3 | 1.44.12 |
| Botocore | 1.44.12 |
| AWS CRT | 0.38.0 |

All Python dependencies are installed inside the
OpsPilot virtual environment.

## 4. AWS Account Setup

- Account access through AWS Builder ID.
- AWS project: Greenfield Adventures.
- Account plan: Free.
- Initial available credits observed: USD 100.
- Initial amount due observed: USD 0.00.
- Free plan expiration displayed: May 27, 2027.
- No paid plan upgrade performed.

The project must remain within the Free plan
and available service eligibility.

## 5. AWS Region Selection

| Parameter | Value |
|---|---|
| Original planned region | ap-south-1 |
| Actual configured region | ap-southeast-2 |
| Region name | Asia Pacific (Sydney) |

Sydney was selected because the existing AWS
project and provisioned resources use that region.

The original Day 31 planning document is preserved
as a historical engineering record.

## 6. Billing and Cost Safeguards

- Budget name: OpsPilot-Zero-Spend-Budget.
- Monthly budget amount: USD 1.00.
- Actual cost alert threshold: USD 0.01.
- Budget email verification remains pending.
- Manual billing monitoring remains necessary.
- Budget alerts are not hard spending limits.
- Sydney-specific service pricing remains unverified.

No paid plan upgrade or unnecessary compute
resources were provisioned.

## 7. Amazon CloudWatch Setup

| Parameter | Value |
|---|---|
| Log group | /opspilot/payment-service |
| Region | ap-southeast-2 |
| Log class | Standard |
| Retention | 7 days |
| Initial log streams | 0 |
| Initial metric filters | 0 |
| Initial subscription filters | 0 |

The log group was created and inspected
through the AWS console.

Live log ingestion and Python log retrieval
were not performed on Day 32.

## 8. Amazon S3 Setup

| Parameter | Value |
|---|---|
| Bucket | opspilot-example-report-bucket |
| Region | ap-southeast-2 |
| Block public access | Enabled |
| Default encryption | SSE-S3 |
| Versioning | Disabled |
| Initial objects | 0 |
| Transfer acceleration | Disabled |
| Static website hosting | Disabled |
| EventBridge integration | Disabled |

The bucket was created and inspected
through the AWS console.

Live Python report uploads and downloads
remain pending.

## 9. Authentication Strategy

Temporary browser-based AWS authentication
was selected instead of permanent access keys.

Authentication workflow:

1. Install AWS CLI.
2. Configure the named AWS profile.
3. Execute aws login.
4. Authenticate using the existing Builder ID.
5. Select the existing AWS project.
6. Authorize temporary credential sharing.
7. Verify identity through AWS STS.

No IAM users or permanent access keys
were created during this setup.

## 10. AWS CLI Configuration

Configure the region:

    aws configure set region ap-southeast-2 --profile opspilot

Authenticate:

    aws login --profile opspilot --region ap-southeast-2

Verify connectivity:

    aws sts get-caller-identity --profile opspilot --region ap-southeast-2 --no-cli-pager

The live identity verification succeeded.

Account identifiers, session identifiers and
authentication tokens are intentionally excluded
from this document.

## 11. Python SDK Installation

Installation command:

    python -m pip install --upgrade boto3 "botocore[crt]"

Verified dependencies:

- boto3==1.44.12
- botocore[crt]==1.44.12
- awscrt==0.38.0

Dependency health verification reported
no broken requirements.

## 12. Live Python Connectivity

A Boto3 session was created using:

- Profile: opspilot
- Region: ap-southeast-2
- Credential provider: login
- AWS service: STS
- Operation: GetCallerIdentity

Observed results:

| Validation | Result |
|---|---|
| Credentials available | Passed |
| AWS identity retrieved | Passed |
| HTTP status | 200 |
| Python connectivity | Passed |
| Resources created by test | 0 |
| Resources modified by test | 0 |

This validates authentication and SDK connectivity,
not complete CloudWatch or S3 integration.

## 13. Current Architecture

    Local OpsPilot Application
                |
                v
       Boto3 / Botocore / CRT
                |
                v
       Temporary AWS Credentials
                |
                v
          AWS Cloud (Sydney)
           /             \
          v               v
      CloudWatch         Amazon S3
      Incident Logs      Incident Reports

The authentication layer is verified.

The CloudWatch and S3 application adapters
remain planned components.

AI inference continues to use local Ollama
models without paid inference APIs.

## 14. Dependency Manifest Update

Three AWS-related dependencies were added
to requirements.txt.

Existing runtime dependencies were preserved.

Direct package versions are pinned, but the
complete transitive dependency graph is not locked.

A fresh-environment installation remains untested.

## 15. Region Configuration Alignment

Updated files:

- .env.example
- app/config.py
- test_config.py
- infra/iam/opspilot-policy.example.json
- docs/AWS_COST_STRATEGY.md

The active configuration now uses ap-southeast-2.

The IAM policy template was updated locally.
It has not been applied to the AWS account.

All 29 configuration tests passed in 0.03 seconds.

## 16. Debugging Journal

### Issue 1: Legacy IAM sign-in redirect

Problem:
AWS CLI authentication redirected to the legacy
IAM username and password sign-in page.

Observation:
The account had zero IAM users.

Resolution:
Switched to the new AWS sign-in experience
and authenticated using the existing Builder ID.

Status: Resolved.

### Issue 2: AWS profile not found

Problem:
Browser authorization succeeded, but the CLI
profile was not available for STS verification.

Observed error:

    The config profile (opspilot) could not be found

Resolution:
Configured the named profile region before
retrying browser authentication.

Verification:
AWS CLI reported that the profile was updated
successfully, followed by successful STS verification.

Status: Resolved.

### Issue 3: Budget email verification

Problem:
Budget notification confirmation remained pending
after attempts to verify the email subscription.

Current mitigation:
Manually monitor the AWS billing dashboard.

Status: Unresolved.

### Issue 4: Region mismatch

Problem:
The original application configuration targeted
Mumbai while the actual AWS resources use Sydney.

Resolution:
Updated active configuration, tests, IAM template
and pricing verification documentation.

Verification:
All 29 configuration tests passed.

Status: Resolved.

## 17. Final Regression Results

| Metric | Result |
|---|---|
| Total tests | 261 |
| Passed tests | 261 |
| Failed tests | 0 |
| Regression execution time | 0.37 seconds |
| Application statements | 309 |
| Missed statements | 0 |
| Statement coverage | 100% |
| Coverage execution time | 0.65 seconds |
| Broken dependencies | 0 |
| Tracked diff whitespace errors | 0 |

The existing application remains regression-tested
after AWS dependency and configuration changes.

Statement coverage does not establish complete
correctness or cloud integration coverage.

## 18. Application Coverage Breakdown

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| __init__.py | 0 | 0 | 100% |
| ai_investigator.py | 74 | 0 | 100% |
| config.py | 39 | 0 | 100% |
| incident_manager.py | 11 | 0 | 100% |
| investigator.py | 10 | 0 | 100% |
| log_tools.py | 12 | 0 | 100% |
| logger.py | 20 | 0 | 100% |
| model_selector.py | 50 | 0 | 100% |
| models.py | 35 | 0 | 100% |
| report_generator.py | 9 | 0 | 100% |
| report_storage.py | 49 | 0 | 100% |
| Total | 309 | 0 | 100% |

## 19. Security and Current Limitations

- Current temporary session uses AccountFullAccessRole.
- Least-privilege application permissions remain pending.
- Temporary credentials must not be committed.
- Session expiration and reauthentication need handling.
- Budget email verification remains pending.
- Sydney-specific pricing remains unverified.
- CloudWatch and S3 application adapters are not implemented.
- No live CloudWatch ingestion or S3 uploads were tested.
- The IAM template has not been deployed or authorization-tested.
- Final post-setup billing verification remains pending.

Temporary credentials improve credential security,
but do not automatically provide least privilege.

## 20. Day 33 Preparation

Planned next milestone: CloudWatch integration.

Before live application operations:

1. Review Sydney-specific pricing and Free plan eligibility.
2. Verify billing status.
3. Establish least-privilege access.
4. Implement a bounded CloudWatch log retrieval adapter.
5. Handle missing credentials and expired sessions.
6. Handle access denial and network failures.
7. Implement pagination and event limits.
8. Create mocked unit tests.
9. Preserve existing local functionality.
10. Perform controlled live verification only when safe.

## 21. Day 32 Status

- AWS environment setup: Completed.
- AWS CLI authentication: Verified.
- Python AWS connectivity: Verified.
- Region alignment: Completed.
- Regression testing: Passed.
- Documentation: Prepared.
- Final Git commit: Pending.
- Outstanding security and cost limitations: Documented.
