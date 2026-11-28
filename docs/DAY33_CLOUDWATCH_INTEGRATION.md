# OpsPilot - Day 33: CloudWatch Integration

Date: November 28, 2026
Project: OpsPilot - AI Incident Response Agent
Roadmap: Day 33 of 40
Development branch: main

---

## 1. Objective

Develop a secure, bounded and independently testable
Amazon CloudWatch Logs retrieval adapter.

The adapter prepares OpsPilot for cloud-based incident
investigation while preserving its existing local
investigation functionality.

Today's implementation was validated locally using
mocked AWS clients and simulated AWS exceptions.

Live CloudWatch retrieval is deferred until the
remaining security and integration prerequisites
are reviewed.

## 2. Starting Baseline

Day 32 commit:

    0fb8687

Starting automated tests: 261
Starting application statements: 309
Starting statement coverage: 100%

The repository was clean at the beginning of Day 33.

AWS CLI and Python SDK installation had already
been completed on Day 32.

## 3. Development Environment

- Device: Apple Silicon MacBook Air
- Architecture: arm64
- Python: 3.12.16
- AWS CLI: 2.42.4
- Boto3: 1.44.12
- Botocore: 1.44.12
- AWS CRT: 0.38.0
- AWS profile: opspilot
- AWS region: ap-southeast-2
- Region name: Asia Pacific (Sydney)
- Development branch: main

Dependency verification:

    python -m pip check

Result: No broken requirements found.

## 4. AWS Billing and Cost Safeguards

The AWS console displayed the following during
the Day 33 billing review:

- Account plan: Free
- Available credits: USD 120
- Current month displayed cost: USD 0.00
- Amount due: USD 0.00
- Displayed free-plan duration: 182 days

Budget configuration:

- Budget: OpsPilot-Zero-Spend-Budget
- Monthly budget amount: USD 1.00
- Actual cost alert threshold: Above USD 0.01
- Email verification: 1 of 1 verified
- Displayed budget status: Healthy

The pending budget email verification from Day 32
was resolved during Day 33.

Important limitations:

- Budget alerts are not hard spending limits.
- Billing information can be delayed.
- Actual alert delivery has not been tested.
- Exact Sydney-region paid rates remain unverified.
- No paid-plan upgrade was performed.
- No new AWS resources were provisioned today.
- No live AWS API requests were made in today's
  documented local development exercises.

## 5. CloudWatch Concepts

Amazon CloudWatch Logs stores application and
infrastructure log events.

Log hierarchy:

    CloudWatch Logs
        |
        +-- Log Group
                |
                +-- Log Stream
                        |
                        +-- Log Event

A log group organizes related log streams.

A log stream represents a sequence of log events
from a particular source.

A log event contains a message and timestamp.

The existing OpsPilot log group is:

    /opspilot/payment-service

The previously configured retention period is
seven days.

The FilterLogEvents API supports retrieving
matching events across log streams.

Pagination is required when a single API response
does not contain all matching events.

An empty page can still contain a pagination token.

## 6. CloudWatch Adapter Architecture

Target architecture:

    Amazon CloudWatch Logs
              |
              v
    Configured Boto3 Client
              |
              v
    Request Validation
              |
              v
    UTC Time Window Calculation
              |
              v
    Single Page Retrieval
              |
              v
    Bounded Pagination
              |
              v
    Structured Error Handling
              |
              v
    Structured Retrieval Result
              |
              v
    Future OpsPilot Investigation Integration

The AWS interaction layer was tested with mocks.

The final connection to the existing incident
manager remains a future integration task.

## 7. Public Application Interfaces

File:

    app/cloudwatch_tools.py

Seven application functions:

1. validate_log_request
2. calculate_time_window
3. create_cloudwatch_client
4. fetch_log_page
5. fetch_cloudwatch_logs
6. classify_cloudwatch_error
7. retrieve_cloudwatch_logs

All seven functions were verified to exist
exactly once.

No duplicate application functions were found.

## 8. Request Validation

The adapter validates the following inputs:

| Parameter | Accepted values |
|---|---|
| Log group | Nonempty string |
| Lookback minutes | Integer from 1 to 1440 |
| Maximum events | Integer from 1 to 1000 |
| Filter pattern | Nonempty string |
| Maximum pages | Integer from 1 to 100 |

Default retrieval configuration:

- Lookback: 60 minutes
- Maximum events: 100
- Filter pattern: ERROR
- Maximum pages: 10

Boolean values are rejected for integer limits.

Invalid requests are rejected before the
CloudWatch retrieval API is called.

Validation currently checks basic types and
ranges, not all AWS-specific naming and
filter-pattern syntax requirements.

## 9. UTC Timestamp Handling

The adapter calculates a timezone-aware search
window using Unix timestamps in milliseconds.

Calculation:

    end_time = current Unix time in milliseconds

    start_time = end_time -
                 (lookback_minutes * 60 * 1000)

A 60-minute search window represents:

    60 * 60 * 1000 = 3600000 milliseconds

The implementation supports an injected
reference time for deterministic testing.

Naive datetime objects and invalid reference
times are rejected.

Search windows preceding the Unix epoch
are rejected.

All pages within one retrieval operation use
the same reference time.

## 10. AWS Client Configuration

The client factory uses boto3.Session.

Configuration:

- AWS region: Explicitly supplied
- AWS profile: Optional
- Service: logs
- Connection timeout: 5 seconds
- Read timeout: 10 seconds
- Retry mode: standard
- Total maximum SDK attempts: 3

Credentials are obtained through the AWS
credential provider chain.

No permanent AWS access keys are embedded
in the implementation.

SDK retry and timeout settings do not constitute
a strict overall operation deadline.

## 11. Single Page Retrieval

The fetch_log_page function constructs a
FilterLogEvents request containing:

- logGroupName
- startTime
- endTime
- filterPattern
- limit
- nextToken, when supplied

The original AWS response is returned to the
pagination layer.

Pagination tokens are treated as opaque strings.

The first request does not contain a token.

A Botocore Stubber exercise verified the expected
request and simulated response without making
a live AWS request.

## 12. Bounded Pagination

The fetch_cloudwatch_logs function retrieves
multiple pages while enforcing configured limits.

Implemented safeguards:

- Maximum total event count
- Maximum page count
- Fixed search window across pages
- Remaining event limit per request
- Repeated-token detection
- Circular-token detection
- Empty intermediate page handling
- Invalid returned-token rejection
- Oversized response truncation

Supported stop reasons:

| Stop reason | Meaning |
|---|---|
| exhausted | No further pagination token |
| event_limit | Maximum event count reached |
| page_limit | Maximum page count reached |
| repeated_token | Previously observed token returned |

The complete flag is true only when retrieval
ends with the exhausted stop reason.

Completeness describes the bounded retrieval
operation, not a guarantee that every relevant
real-world incident event exists in CloudWatch.

The pagination layer does not currently
deduplicate events.

## 13. Exception Handling

The lower-level retrieval engine propagates
original exceptions.

The error classifier converts exceptions into
structured categories:

| Category | Retryable guidance |
|---|---|
| authentication | False |
| authorization | False |
| resource | False |
| throttling | True |
| network | True |
| service | True |
| validation | False |
| unknown | False |

The classifier returns:

- category
- code
- message
- recommendation
- retryable

Known errors receive predefined diagnostic
messages and recommendations.

Unknown error codes are normalized to:

    UnknownCloudWatchError

Raw AWS error messages are not included in
the tested structured failure responses.

The retryable flag provides guidance; it does
not automatically trigger an application-level
retry.

## 14. Structured Retrieval Responses

The retrieve_cloudwatch_logs function exposes
a higher-level retrieval interface.

Successful response:

    {
        "success": true,
        "data": {
            "events": [],
            "event_count": 0,
            "pages_fetched": 1,
            "complete": true,
            "stop_reason": "exhausted",
            "start_time": 0,
            "end_time": 3600000
        },
        "error": null
    }

The timestamps above are illustrative.

Failed response:

    {
        "success": false,
        "data": null,
        "error": {
            "category": "authorization",
            "code": "AccessDeniedException",
            "message": "AWS denied access to CloudWatch logs.",
            "recommendation": "Review IAM permissions for the log group.",
            "retryable": false
        }
    }

A successful empty retrieval is distinguished
from a failed retrieval.

An incomplete bounded retrieval preserves its
completeness metadata.

If an exception occurs during pagination,
the structured failure response does not
return previously collected partial events.

## 15. Permanent Testing Strategy

Test file:

    test_cloudwatch_tools.py

| Test category | Tests |
|---|---:|
| Request validation | 26 |
| Timestamp validation | 20 |
| AWS client factory | 13 |
| Single-page retrieval | 11 |
| Pagination tokens | 9 |
| Bounded pagination | 31 |
| Exception propagation | 11 |
| Error classification | 9 |
| Structured retrieval | 14 |
| Targeted coverage tests | 7 |
| Total | 151 |

Unique test functions: 53

Parameterized tests allow multiple input
scenarios to exercise the same test function.

Testing techniques:

- unittest.mock.Mock
- unittest.mock.patch
- pytest parameterization
- pytest exception assertions
- Deterministic reference timestamps
- Simulated AWS service errors
- Botocore Stubber in an earlier local exercise

The earlier temporary validation exercises
recorded 144 passing checks.

Those checks are separate from the permanent
test count and must not be added to the
permanent regression total.

## 16. Coverage Gap Resolution

Initial permanent CloudWatch test count: 144

Initial CloudWatch statement coverage: 97%
Initial CloudWatch combined coverage: 97%
Initial application statement coverage: 99%

Missing CloudWatch statements:

    68, 377-379

Additional missing branch transition:

    323 -> 326

The exact source lines were inspected.

Seven additional permanent tests were added:

1. Automatic current UTC timestamp
2. Empty AWS error code
3. Null AWS error code
4. Numeric AWS error code
5. Missing AWS error code
6. InvalidParameterException
7. ValidationException

Final CloudWatch statement coverage: 100%
Final CloudWatch branch coverage: 100%
Final application statement coverage: 100%

No production-code modification was required
during this targeted coverage improvement.

## 17. Final Regression Results

Final ordinary test execution:

- CloudWatch tests: 151 passed in 0.17 seconds
- Complete regression: 412 passed in 0.47 seconds
- Test collection: 412 tests in 0.22 seconds
- Test failures: 0

Final coverage execution:

- CloudWatch statement coverage: 100%
- CloudWatch executable statements: 137
- Missing CloudWatch statements: 0
- CloudWatch branches: 64
- Partial CloudWatch branches: 0
- Application statement coverage: 100%
- Application executable statements: 446
- Missing application statements: 0

Application statement coverage breakdown:

| Module | Statements | Coverage |
|---|---:|---:|
| __init__.py | 0 | 100% |
| ai_investigator.py | 74 | 100% |
| cloudwatch_tools.py | 137 | 100% |
| config.py | 39 | 100% |
| incident_manager.py | 11 | 100% |
| investigator.py | 10 | 100% |
| log_tools.py | 12 | 100% |
| logger.py | 20 | 100% |
| model_selector.py | 50 | 100% |
| models.py | 35 | 100% |
| report_generator.py | 9 | 100% |
| report_storage.py | 49 | 100% |
| Total | 446 | 100% |

Test growth:

    Starting tests: 261
    New permanent tests: 151
    Final tests: 412

Test count increased by approximately 57.85%.

Execution times are individual local observations,
not formal performance benchmarks.

## 18. Source Quality Audit

Application file:

    app/cloudwatch_tools.py

- Lines: 432
- Size: 11128 bytes
- Application functions: 7
- Duplicate functions: 0
- Trailing whitespace lines: 0
- Python syntax: Passed

Test file:

    test_cloudwatch_tools.py

- Lines: 1361
- Size: 28729 bytes
- Unique test functions: 53
- Duplicate test functions: 0
- Trailing whitespace lines: 0
- Python syntax: Passed

Combined implementation and test code:

- Total lines: 1793
- Total bytes: 39857

Dependency health: Passed
Tracked-file whitespace check: Passed

The untracked Python files were independently
checked for trailing whitespace and final newlines.

The staged Git whitespace check will be performed
before the final commit.

## 19. Debugging Journal

### DAY33-DEBUG-001: Terminal Rendering Issue

Symptom:

VS Code integrated terminal displayed rendering
artifacts and missing glyphs.

Suggested troubleshooting:

- Reload the VS Code window.
- Disable terminal GPU acceleration if necessary.

Outcome:

Subsequent terminal output was readable.

The exact recovery action was not confirmed.

### DAY33-DEBUG-002: Duplicate Function Guard

Symptom:

A source update raised:

    AssertionError:
    Log retrieval function already exists.

Cause:

The target retrieval function was already present
when the guarded update was attempted.

Resolution:

Inspected the existing function and verified
function uniqueness and Python syntax.

The duplicate guard prevented an unnecessary
overwrite.

No additional implementation change was required.

### DAY33-DEBUG-003: Incomplete Coverage

Symptom:

All 405 project tests passed, but CloudWatch
coverage remained at 97%.

Cause:

Automatic timestamp generation, invalid error
codes and AWS validation errors had untested paths.

Resolution:

Added seven targeted permanent tests.

Outcome:

- 412 project tests passed
- 100% application statement coverage
- 100% CloudWatch statement and branch coverage

## 20. Security and Current Limitations

The following limitations remain:

- Live CloudWatch retrieval has not been verified.
- Actual AWS authorization for the adapter remains
  untested.
- The current AWS login role has broad access.
- The least-privilege IAM policy template has not
  been applied or validated against live resources.
- Malformed response structures are not fully
  validated.
- Log event deduplication is not implemented.
- Successful raw log messages may contain sensitive
  information and require downstream safeguards.
- CloudWatch client creation failures occur outside
  the structured retrieval wrapper.
- The broad exception boundary can classify
  unexpected programming errors as unknown failures.
- Malformed ClientError structures could cause
  classifier failures.
- The adapter is not yet connected to the existing
  incident manager.
- Full application branch coverage was not measured.
- Complete test coverage does not guarantee
  defect-free software.
- Exact AWS paid rates remain unverified.
- Pagination limits are not hard monetary caps.
- No paid-plan upgrade is authorized.

Future cloud operations must preserve the
zero-additional-expenditure development constraint.

## 21. Day 34 Preparation

Planned next milestone:

    Cloud log collection and evidence integration

Proposed tasks:

1. Review AWS authentication and authorization.
2. Reconfirm billing safeguards.
3. Review CloudWatch event structures.
4. Convert cloud log events into OpsPilot evidence.
5. Implement service-specific evidence selection.
6. Preserve retrieval completeness information.
7. Handle empty and failed retrieval separately.
8. Test local and cloud evidence compatibility.
9. Add permanent automated integration tests.
10. Document results and commit changes.

Live cloud operations remain conditional on
security and cost prerequisites.

Mock-based development remains the fallback.

## 22. Day 33 Status

| Milestone | Status |
|---|---|
| Environment verification | Completed |
| Billing and security review | Completed with limitations |
| CloudWatch concepts | Completed |
| Mock API testing | Completed |
| CloudWatch adapter | Completed locally |
| Bounded pagination | Completed |
| Structured exception handling | Completed |
| Permanent automated tests | Completed |
| Coverage verification | Completed |
| Final source audit | Completed |
| Final regression | Completed |
| Documentation | Prepared |
| Git commit | Pending |

Final verified permanent tests: 412

Application statement coverage: 100%

CloudWatch branch coverage: 100%

Live AWS requests during today's documented
local development exercises: 0

Day 33 implementation and testing milestone
completed locally.

Final repository commit remains pending.

---

End of Day 33 engineering documentation.
