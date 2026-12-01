# Day 36 - Secure Cloud Report Storage

## Objective

Implement secure configuration-based incident report
persistence using local JSON storage and Amazon S3.

## Completed components

- Shared validated and redacted report builder.
- S3 bucket and report identifier validation.
- Configured S3 client with bounded timeouts and retries.
- Conditional uploads to prevent duplicate overwrites.
- SSE-S3 encryption request.
- Maximum report size validation.
- Safe S3 error classification.
- Bounded report retrieval and JSON validation.
- Paginated report listing with bounded requests.
- Local and hybrid storage routing.
- Incident manager persistence coordination.
- Defensive response validation.
- Separation of investigation and persistence statuses.

## Architecture

Incident
    -> Configured investigation
    -> Validated investigation result
    -> Storage router
        -> Local mode: JSON file
        -> Hybrid mode: Amazon S3
    -> Final incident response

Failed investigations skip persistence.

Hybrid storage failures do not silently fall back
to local storage.

## Security controls

- Restricted report identifiers and S3 object keys.
- Credential redaction before report persistence.
- Conditional S3 writes using IfNoneMatch.
- AES256 server-side encryption request.
- Generic errors without raw exception messages.
- Bounded report sizes and pagination.
- Duplicate report protection.
- No S3 deletion functionality.
- Validation of persistence response contracts.

## Verified test results

Day 35 baseline: 1016 passing tests.
Day 36 final Step 8: 1591 passing tests.
New permanent tests: 575.

| Module | New tests | Coverage |
|---|---:|---:|
| S3 storage | 383 | 100% |
| Storage router | 89 | 100% |
| Routed incident manager | 103 | 99% module coverage |
| Total application | 1591 | 99% |

Executable statements: 1269.
Uncovered statements: 2.
Branch opportunities: 506.
Partial branches: 2.

Remaining uncovered lines:
- app/evidence_security.py:133
- app/incident_manager.py:342

These gaps are retained for later review rather than
adding artificial tests solely to increase coverage.

Dependency validation: passed.
Source integrity validation: passed.

## AWS environment

Region: ap-southeast-2 (Sydney).
Storage service: Amazon S3.
CloudWatch is the configured cloud evidence source.

The existing IAM policy template follows restricted
report-prefix permissions.

## Cost and limitations

No live AWS requests were required for Day 36 tests.
No additional cloud resources were provisioned.

S3 integration was tested using simulated responses.
Local integration used temporary filesystem storage.
Investigation dependencies were mocked in permanent
storage integration tests.

Actual AWS permissions, live upload and retrieval,
and production deployment remain unverified.

The IAM template has not been applied or verified
against live permissions.

Regex redaction is not a comprehensive secret detector.
S3 versioning is disabled.
Listing metadata does not prove report content validity.
Ambiguous write outcomes require verification before retry.
AWS Free plan credits are not a hard spending cap.

The legacy dashboard still requires cloud integration.

## Next milestone

Day 37 - Application deployment preparation.

Continue with local or free-plan-compatible approaches.
Do not upgrade the AWS account or provision chargeable
resources without explicit approval.
