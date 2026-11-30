# Day 35 - Cloud Incident Investigation

Date: 30 November 2026
Project: OpsPilot
Roadmap: Day 35 of 40

## 1. Objective

Integrate local and cloud evidence collection with
secure AI investigation and validated report storage.

Preserve compatibility with the existing local
investigation workflow.

## 2. Architecture

    Incident Request
           |
    Application Configuration
           |
    Evidence Router
       /          |
    Local      CloudWatch
       |          |
    Unified Evidence Result
           |
    Evidence Security
           |
    Secure AI Investigator
           |
    Investigation Status
           |
    Validated JSON Report

## 3. Production Modules

New modules:

- app/evidence_router.py
- app/evidence_security.py

Extended modules:

- app/ai_investigator.py
- app/incident_manager.py
- app/report_storage.py

## 4. Evidence Routing

Local mode collects local application logs.

Hybrid mode collects AWS CloudWatch evidence
through an explicitly supplied client.

Both modes return a consistent evidence envelope.

Unsupported modes and missing clients produce
controlled failure results.

## 5. Sensitive Data Protection

Implemented pattern-based redaction for:

- Named passwords and credentials
- API keys and access tokens
- Authorization headers
- AWS access key identifiers
- Database connection credentials
- Email addresses
- Supported PEM private key formats

Redaction operates on copies of validated objects.

Raw and sanitized input sizes are checked.

Redaction is not a comprehensive secret detector.

## 6. Input Validation Limits

| Parameter | Limit |
|---|---:|
| Individual evidence characters | 4000 |
| Evidence items | 100 |
| Combined evidence characters | 24000 |
| Incident ID characters | 128 |
| Service name characters | 256 |
| Secure prompt characters | 60000 |

Character limits are not model token limits.

Mutable Pydantic objects are revalidated before use.

## 7. Secure AI Investigation

System instructions and untrusted incident data
are separated into different messages.

Incident data is serialized as JSON.

Sensitive input is redacted before inference.

Model responses are validated using Pydantic.

Supporting evidence must match supplied evidence.

Unsupported confidence is reduced to low.

Sensitive output text is redacted.

Model failures trigger fallback where supported.

Empty evidence bypasses model inference.

AI hypotheses are advisory and require verification.

## 8. Investigation Status Management

| Collection | Investigation outcome |
|---|---|
| Completed with supporting evidence | Completed |
| Completed without supporting evidence | Insufficient evidence |
| Empty | Insufficient evidence |
| Incomplete | Incomplete |
| Failed | Failed |

Incomplete evidence forces low confidence and
an explicit uncertainty statement.

Unexpected collection exceptions return a
controlled failure without exposing raw details.

## 9. Report Persistence

Report identifiers use a restricted filename format.

Unsafe identifiers are rejected.

Report status and collection metadata are validated.

Successful investigations are saved as JSON.

Failed investigations are not saved.

Exclusive file creation prevents overwriting
an existing report.

Partial-write cleanup is attempted after
filesystem writing failures.

Persistence status is tracked independently
from investigation status.

## 10. Permanent Automated Tests

| Test file | Cases |
|---|---:|
| test_evidence_security.py | 142 |
| test_evidence_router.py | 29 |
| test_secure_ai_investigator.py | 38 |
| test_configured_report_storage.py | 84 |
| test_configured_incident.py | 71 |
| test_day35_final_boundaries.py | 2 |
| Total new tests | 366 |

Previous project tests: 650
Current project tests: 1016
Passing tests: 1016
Failing tests: 0

New permanent test functions: 101
New permanent test lines: 2695
Net new production lines: 1128

## 11. Coverage Results

Executable application statements: 882
Covered statements: 881
Missing statements: 1
Branch opportunities: 332
Partial branches: 1

Statement coverage: approximately 99.89 percent.
Reported combined coverage: 99 percent.

Evidence security retains one defensive type check
after strict model validation.

This branch is intentionally not forced through
artificial mocking.

All other measured application modules report
100 percent combined coverage.

## 12. Security Findings and Resolutions

SEC-001: Quoted JSON Bearer authorization.
Resolution: Extended authorization redaction.

SEC-002: Quoted JSON Basic authorization.
Resolution: Extended authorization redaction.

SEC-003: Escaped quotation in credential values.
Resolution: Improved quoted-value handling.

SEC-004: Missing credential value consumes next line.
Resolution: Restricted whitespace matching.

SEC-005: Supported PEM private key material exposed.
Resolution: Added private key block redaction.

SEC-006: Mutated incident identifier type.
Resolution: Strict incident revalidation.

SEC-007: Mutated service name type.
Resolution: Strict incident revalidation.

SEC-008: Unexpected collector exception escapes.
Resolution: Controlled collection exception boundary.

All eight reproduced findings were addressed
and the original audit scenarios passed afterward.

These results do not establish complete security.

## 13. Debugging Journal

### DAY35-DEBUG-001

Problem: Generated Python source contained an
incorrect escaped newline.

Detection: Syntax compilation failed before writing.

Resolution: Used chr(10) for source assembly.

Lesson: Compile generated source before saving it.

### DAY35-DEBUG-002

Problem: Evidence expansion test exceeded the raw
input limit instead of the sanitized input limit.

Resolution: Corrected the input length and asserted
the exact sanitized-size validation error.

Lesson: Boundary tests must reach the intended
validation condition.

### DAY35-DEBUG-003

Problem: Two terminal commands were concatenated,
creating an invalid Git option.

Resolution: Git status executed successfully afterward.

Lesson: Keep shell commands separated by newlines.

## 14. AWS Cost and Safety

AWS free plan was inspected during Day 35.

Billing displayed zero amount due at inspection.

The existing budget alert was inspected.

Budget alerts are not hard spending limits.

No new AWS resources were provisioned today.

CloudWatch and Ollama responses were mocked
during permanent integration testing.

No live cloud requests or real model inference
were required by today's new tests.

Additional expenditure target: zero INR.

## 15. Known Limitations

- Live cloud investigation remains unverified.
- Actual model reasoning quality remains unverified.
- Prompt injection resistance is not guaranteed.
- Pattern-based redaction cannot detect every secret.
- Encoded and truncated credentials may be missed.
- Filesystem symlink protection requires review.
- Legacy AI workflow is not fully migrated.
- Dashboard integration remains pending.
- Cloud configuration permits event limits greater
  than the secure evidence item limit.
- Cloud report storage is not implemented yet.
- Coverage measures execution, not total correctness.

## 16. Interview Preparation

### Q1. Why use an evidence router?

It separates evidence source selection from
investigation logic and provides a consistent
interface for local and cloud collection.

### Q2. How do you protect sensitive log data?

Validate inputs, redact supported credential
patterns, enforce size limits and sanitize
data before inference and persistence.

### Q3. How do you reduce AI hallucination?

Validate structured model output and require
supporting evidence to match supplied evidence.
Treat root cause hypotheses as unconfirmed.

### Q4. Why distinguish incomplete and empty evidence?

Empty means collection completed without matches.
Incomplete means collection did not fully succeed.
Incomplete investigations must communicate uncertainty.

### Q5. How do you prevent report overwrites?

Use exclusive file creation and handle
FileExistsError separately.

### Q6. How do you test AWS without spending money?

Use mocked CloudWatch clients to simulate
successful responses, malformed events and errors.

### Q7. Why is investigation status separate from
persistence status?

An investigation can succeed while report storage
fails. Separate statuses preserve this distinction.

### Q8. Does 99 percent coverage guarantee security?

No. Coverage measures executed code paths.
Security also requires threat analysis, realistic
testing and ongoing review.

### Q9. Why separate system instructions and log data?

Logs are untrusted data. Separating them from
system instructions helps establish a clearer
trust boundary but cannot guarantee resistance
to prompt injection.

### Q10. What happens when no evidence is found?

OpsPilot skips model inference, returns low
confidence and recommends further evidence collection.

## 17. Reproduction Commands

    python -m pytest -q

    python -m pytest --cov=app --cov-branch --cov-report=term-missing -q

    python -m pip check

    git diff --check

## 18. Next Development Milestone

Day 36 - AWS S3 Report Storage

Plan:

- Review AWS free plan eligibility and pricing.
- Design a report storage interface.
- Implement bounded and validated S3 operations.
- Test with mocked AWS clients first.
- Prevent accidental overwrites.
- Preserve local storage compatibility.
- Avoid additional expenditure.

## 19. Completion Status

Implementation and planned automated tests completed.

Documentation prepared.

Final local Git commit pending.
