# Day 31 - Cloud Readiness and AWS Preparation

## 1. Objective

Prepare OpsPilot for hybrid AWS integration while
preserving existing local functionality, security,
reliability, and zero additional personal expenditure.

## 2. Starting Baseline

- Previous commit: 7407e18.
- Automated tests: 232.
- Application statements: 270.
- Application statement coverage: 100%.
- AWS integration: Not implemented.

## 3. Development Environment

- Platform: macOS on Apple Silicon.
- Python version: 3.12.16.
- Virtual environment: .venv.
- Git branch: main.
- Local AI inference: Ollama.
- Dashboard: Streamlit.

## 4. Repository Health and Debugging

An apparent Python syntax issue was investigated
in the benchmark test files.

Root cause:

Terminal commands had accidentally been pasted
into unsaved VS Code editor buffers.

Resolution:

- Inspected the saved Python files.
- Verified Python syntax.
- Reverted accidental unsaved editor changes.
- Executed targeted regression tests.
- Executed the complete regression suite.

Results:

- Targeted tests: 16 passed.
- Initial full regression: 232 passed.
- No saved application code changes were required.

## 5. Architecture Review

Reviewed the existing application components:

- Incident manager.
- Log collection tools.
- Evidence investigator.
- AI investigation engine.
- Intelligent model routing.
- Report storage.
- Streamlit dashboard.

The existing application remains local.

## 6. Dependency Management

Created:

- requirements.txt
- requirements-dev.txt

Runtime dependencies:

- ollama==0.6.3
- pydantic==2.14.1
- streamlit==1.67.0

Development dependencies:

- pytest==9.2.0
- pytest-cov==7.1.0

Verification:

- Five installed package versions matched.
- No broken requirements were detected.
- AWS SDK installation remains pending.

## 7. Proposed Hybrid Cloud Architecture

Planned processing workflow:

AWS CloudWatch Logs
    |
    v
Python AWS SDK
    |
    v
Local OpsPilot Investigation Engine
    |
    v
Local Ollama AI Inference
    |
    v
Amazon S3 Report Storage
    |
    v
Streamlit Dashboard

The architecture is proposed and has not yet
been implemented or deployed to AWS.

## 8. Environment Configuration

Created app/config.py.

Implemented:

- Immutable AppConfig dataclass.
- Environment-based configuration loading.
- Local and hybrid execution modes.
- AWS region configuration.
- CloudWatch log group configuration.
- S3 report bucket configuration.
- AI routing mode configuration.
- Log lookback validation.
- Maximum log event validation.
- Required hybrid settings validation.

Default settings:

| Setting | Value |
| --- | --- |
| Execution mode | local |
| AWS region | ap-south-1 |
| AI routing mode | legacy |
| Log lookback | 60 minutes |
| Maximum log events | 100 |

The configuration module is not yet connected
to the complete incident processing workflow.

## 9. Configuration Testing

Created test_config.py with 29 automated tests.

Test categories:

- Default configuration.
- Valid hybrid configuration.
- String normalization.
- Environment isolation.
- Invalid configuration rejection.
- Boundary validation.
- Immutable configuration.
- Supported AI routing modes.

Results:

- Configuration tests: 29 passed.
- Covered statements: 39 out of 39.
- Configuration statement coverage: 100%.

## 10. Environment Security

Created .env.example.

Updated .gitignore to protect local environment
configuration while allowing the example template.

Verified ignore behavior for:

- .env
- .env.local
- .env.production
- .env.secret

The example template contains no credential fields.

Automatic dotenv loading has not been implemented.

## 11. AWS Security and IAM Strategy

Created:

- docs/AWS_SECURITY_STRATEGY.md
- infra/iam/opspilot-policy.example.json

Proposed IAM permissions:

- logs:FilterLogEvents
- s3:ListBucket
- s3:GetObject
- s3:PutObject

Security principles:

- Least privilege.
- Resource-scoped permissions.
- Temporary credentials where possible.
- No hardcoded AWS credentials.
- Private report storage.
- Secure transport.
- Evidence validation.
- No automatic execution of AI recommendations.

IAM template validation:

- Ten local policy checks passed.
- Three policy statements.
- No wildcard IAM actions.

Live AWS authorization remains unverified.

## 12. Cloud Cost Planning

Target additional personal expenditure: INR 0.

Proposed monthly workload:

| Metric | Estimate |
| --- | --- |
| CloudWatch log groups | 1 |
| Monthly log events | 3000 |
| Monthly raw log ingestion | 3 MB |
| Log retention | 7 days |
| Retained raw logs | 0.70 MB |
| S3 buckets | 1 |
| Monthly reports | 100 |
| New monthly report storage | 1 MB |
| Monthly investigations | 300 |
| EC2 instances | 0 |
| Cloud GPU instances | 0 |
| Paid AI API requests | 0 |

These values are illustrative workload estimates,
not actual billing measurements or spending limits.

AWS account eligibility and current regional
pricing must be verified before provisioning.

## 13. Cloud Readiness Validation

File integrity:

- Required files: 10/10.
- Python syntax checks: 2/2.
- IAM JSON checks: 3/3.
- Documentation checks: 3/3.

Configuration readiness:

- Checks passed: 12/12.
- Local configuration verified.
- Simulated hybrid configuration verified.
- Environment isolation verified.

Dependency health:

- Virtual environment verified.
- Dependency manifests verified.
- Installed version checks: 5/5.
- Broken requirements: zero.

## 14. Final Regression Results

| Metric | Result |
| --- | --- |
| Full regression tests | 261 passed |
| Regression execution time | 0.34 seconds |
| Configuration tests | 29 passed |
| Configuration test time | 0.05 seconds |
| Configuration statements | 39 |
| Configuration missed statements | 0 |
| Application statements | 309 |
| Application missed statements | 0 |
| Application statement coverage | 100% |
| Full coverage execution time | 0.65 seconds |
| Broken requirements | 0 |
| AWS API calls during preparation | 0 |
| AWS resources provisioned | 0 |

## 15. Application Coverage Breakdown

| Module | Statements | Missed | Coverage |
| --- | --- | --- | --- |
| app/__init__.py | 0 | 0 | 100% |
| app/ai_investigator.py | 74 | 0 | 100% |
| app/config.py | 39 | 0 | 100% |
| app/incident_manager.py | 11 | 0 | 100% |
| app/investigator.py | 10 | 0 | 100% |
| app/log_tools.py | 12 | 0 | 100% |
| app/logger.py | 20 | 0 | 100% |
| app/model_selector.py | 50 | 0 | 100% |
| app/models.py | 35 | 0 | 100% |
| app/report_generator.py | 9 | 0 | 100% |
| app/report_storage.py | 49 | 0 | 100% |
| Total | 309 | 0 | 100% |

## 16. Engineering Improvements

Compared with Day 30:

- Automated tests increased from 232 to 261.
- Added 29 configuration tests.
- Test count increased by 12.5%.
- Covered application statements increased by 39.
- Maintained 100% application statement coverage.
- Introduced dependency manifests.
- Introduced environment-based configuration.
- Documented cloud architecture.
- Documented IAM and security strategy.
- Documented cloud cost safeguards.

## 17. Debugging Journal

Issue 1:

Accidental terminal command paste into unsaved
Python editor buffers.

Resolution:

Reverted accidental changes and verified saved
files through syntax and regression testing.

Issue 2:

An empty test_config.py file was manually created
before executing the file-generation script.

Resolution:

The overwrite guard correctly rejected the operation.
The empty file was safely removed and the generation
script was executed successfully.

Engineering lesson:

Validate file state before modifying project files.
Distinguish editor-buffer errors from saved-file errors.

## 18. Current Limitations

- AWS CLI installation remains pending.
- Boto3 and Botocore are not installed.
- AWS account eligibility is unverified.
- Actual AWS regional pricing is unverified.
- Live AWS authentication is unverified.
- CloudWatch adapter is not implemented.
- S3 adapter is not implemented.
- Configuration is not wired into the incident workflow.
- IAM policy has not been validated against live AWS.
- Transitive dependency versions are not fully locked.
- Fresh dependency installation has not been tested.
- Statement coverage does not establish branch coverage
  or complete application correctness.
- Budget alerts are not guaranteed spending caps.

## 19. Day 32 Preparation

Planned tasks:

- Verify AWS account eligibility.
- Verify free-plan and credit conditions.
- Review required service availability and pricing.
- Prepare AWS SDK dependencies.
- Design safe credential handling.
- Configure local AWS mocking where appropriate.
- Perform authentication only when safe and authorized.
- Avoid paid infrastructure provisioning.

If zero personal expenditure cannot be ensured,
continue with mocked AWS services and local alternatives.

## 20. Day 31 Status

Local cloud readiness preparation is complete.

All 261 automated tests passed.

Application statement coverage remains 100%.

Live AWS integration is pending.

Final documentation review and Git commit are pending.
