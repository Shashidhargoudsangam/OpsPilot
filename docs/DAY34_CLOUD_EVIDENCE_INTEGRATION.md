# Day 34 - Cloud Evidence Integration

## 1. Project Information

- Project: OpsPilot
- Date: November 29, 2026
- Roadmap: Day 34 of 40
- Python: 3.12.16
- Previous commit: 38dd847
- Branch: main

## 2. Objective

Integrate CloudWatch log retrieval with the existing
Evidence model through validation, deduplication,
service filtering and structured error handling.

## 3. Architecture

    CloudWatch
        |
        v
    Log retrieval
        |
        v
    Response validation
        |
        v
    Event validation
        |
        v
    Deduplication
        |
        v
    Service filtering
        |
        v
    Evidence and metadata
        |
        v
    Collection status

## 4. Production Functions

| Function | Responsibility |
|---|---|
| validate_cloudwatch_event | Validate event fields |
| cloudwatch_event_to_evidence | Convert events |
| normalize_service_name | Normalize service |
| cloudwatch_event_matches_service | Filter events |
| deduplicate_cloudwatch_events | Remove duplicates |
| process_cloudwatch_events | Process event batches |
| build_collection_error | Build structured errors |
| build_collection_failure | Build failure responses |
| validate_retrieval_response | Validate response contract |
| collect_cloudwatch_evidence | Coordinate collection |

## 5. Implementation Details

- Required fields: eventId, logStreamName, timestamp, message.
- Reject malformed events and boolean timestamps.
- Strip external message whitespace.
- Preserve internal whitespace and Unicode.
- Normalize service names using casefold().
- Match service names against streams or messages.
- Deduplicate using a set of event IDs.
- Preserve first occurrence and event order.
- Maintain the existing Evidence schema.
- Store cloud metadata separately.
- Validate retrieval counters and pagination metadata.
- Return structured failures for invalid responses.

## 6. Collection Status

| Status | Success | Complete |
|---|---|---|
| completed | True | True |
| empty | True | True |
| incomplete | True | False |
| failed | False | False |

Overall completeness requires both retrieval and
processing completeness.

Empty evidence does not prove service health.

## 7. Multi-Page Integration

| Metric | Value |
|---|---:|
| Pages | 3 |
| Received events | 8 |
| Valid events | 7 |
| Invalid events | 1 |
| Unique events | 5 |
| Duplicates | 2 |
| Matched events | 3 |
| Unmatched events | 2 |
| Evidence objects | 3 |

Request limits: 100, 97, 94.

Retrieval complete: True.
Processing complete: False.
Overall status: incomplete.

## 8. Permanent Testing

| Group | Passed |
|---|---:|
| Event validation and conversion | 44 |
| Filtering and deduplication | 42 |
| Batch processing | 20 |
| Response validation | 79 |
| Collector integration | 23 |
| Multi-page pipeline | 30 |
| Total new tests | 238 |

Previous tests: 412.
Final tests: 650.
Final failures: 0.
Temporary checks: 281.

Temporary checks include assertions and scenarios,
not independent permanent pytest cases.

## 9. Coverage

| Metric | Result |
|---|---:|
| Application statements | 584 |
| Missed statements | 0 |
| Application statement coverage | 100% |
| Cloud Evidence statements | 138 |
| Cloud Evidence branches | 72 |
| Partial branches | 0 |
| Cloud Evidence combined coverage | 100% |

Full application branch coverage was not measured.

## 10. Source Quality

| File | Lines |
|---|---:|
| app/cloud_evidence.py | 492 |
| test_cloud_evidence.py | 1774 |

Production functions: 10.
Unique test functions: 75.
Duplicate functions: 0.
Trailing whitespace lines: 0.
Python syntax: Passed.
Dependency conflicts: 0.

## 11. Debugging Journal

### DAY34-DEBUG-001

Problem: Invalid service raised ValueError.
Cause: Missing defensive error boundary.
Fix: Return structured InvalidServiceName failure.
Verification: Invalid requests make no retrieval calls.
Status: Resolved for reproduced scenarios.

### DAY34-DEBUG-002

Problem: Malformed retrieval envelope raised TypeError.
Cause: Fields accessed before validation.
Fix: Validate the retrieval envelope.
Verification: InvalidRetrievalResponse returned.
Status: Resolved for reproduced scenarios.

### DAY34-DEBUG-003

Problem: Invalid successful response data raised TypeError.
Cause: Assumed valid data dictionary.
Fix: Validate fields, types, counters and consistency.
Verification: Negative response tests passed.
Status: Resolved for reproduced scenarios.

### DAY34-DEBUG-004

Problem: Two whitespace tests failed.
Cause: Double-escaped tabs and newlines in test literals.
Fix: Correct test inputs without changing production code.
Verification: Five whitespace tests passed.
Status: Resolved.

### DAY34-DEBUG-005

Problem: Terminal displayed heredoc continuation prompt.
Cause: Incomplete documentation command with nested fences.
Fix: Cancel using Control+C and simplify documentation.
Verification: Terminal recovered and 650 tests passed.
Status: Terminal recovery verified.

## 12. AWS Cost and Security

- AWS plan: Free.
- Displayed credits: USD 120.
- Displayed amount due: USD 0.
- Displayed monthly cost: USD 0.
- Displayed expiry: May 27, 2027.
- Monthly budget: USD 1.
- Actual cost alert threshold: USD 0.01.
- Budget email subscription: Verified.
- Region: ap-southeast-2.
- Log group: /opspilot/payment-service.
- Retention: 7 days.
- Live AWS SDK requests today: 0.
- New AWS resources today: 0.
- Additional development cost target: INR 0.

Billing may be delayed.
Budget alerts are not hard spending limits.
Actual alert delivery remains untested.
The IAM policy template has not been deployed.
Do not upgrade to a paid AWS plan.

## 13. Known Limitations

- Live CloudWatch retrieval remains unverified.
- Service substring matching can produce false positives.
- Conflicting duplicate IDs retain the first occurrence.
- Event timestamps are not checked against the query window.
- Request-specific metadata limits need further validation.
- Missing raw AWS events fields may appear as empty pages.
- Malformed raw collections may fail upstream.
- Sensitive log content requires redaction.
- Untrusted logs require prompt injection safeguards.
- Arbitrary structured error text is not sanitized.
- AWS retrieval failures discard partial evidence.
- Evidence relevance does not establish causality.
- Coverage does not guarantee bug-free software.
- AI integration and least-privilege deployment are pending.

## 14. Interview Preparation

Q: How do you convert CloudWatch logs into evidence?

A: Validate events, normalize service names, deduplicate,
filter and convert into the existing Pydantic model.

Q: Why use a set for deduplication?

A: It provides average constant-time membership checks
and average O(n) processing for bounded event sizes.

Q: How do you test without AWS costs?

A: Simulate responses and exceptions using mocks.
Verify pagination, request arguments and processing.

Q: How do you handle incomplete collections?

A: Track retrieval and processing completeness separately.
Return explicit incomplete status with available evidence.

Q: What is statement versus branch coverage?

A: Statement coverage measures executed statements.
Branch coverage measures exercised control-flow paths.

Q: How did you resolve malformed response errors?

A: Introduced defensive validation before accessing
response fields and added permanent negative tests.

Q: How did you identify a test implementation bug?

A: Inspected whitespace inputs and found double escaping.
Corrected the tests without changing production behavior.

## 15. Reproduction Commands

    python -m pytest test_cloud_evidence.py -q

    python -m pytest -q

    python -m pytest test_cloud_evidence.py --cov=app.cloud_evidence --cov-branch --cov-report=term-missing -q

    python -m pytest --cov=app --cov-report=term-missing -q

    python -m pip check

## 16. Day 35 Plan

Integrate cloud evidence with the incident manager.

- Preserve local-mode compatibility.
- Propagate collection status.
- Handle empty and failed collections.
- Avoid unnecessary AI calls.
- Protect sensitive and untrusted log content.
- Verify AI input compatibility.
- Continue mock-based testing.

## 17. Completion Summary

Implementation and testing complete for Day 34 scope.

- Permanent tests: 650/650.
- New permanent tests: 238.
- Temporary checks: 281.
- Debugging issues recorded: 5.
- Application statement coverage: 100%.
- Cloud Evidence combined coverage: 100%.
- Source audit: Passed.
- Final Git commit: Pending at documentation creation.
