# Day 36 - Debugging and Interview Preparation

## Defensive findings

SEC-001: Null upload response caused TypeError.
Fix: Validate response type.

SEC-002: Empty upload response caused KeyError.
Fix: Validate required response fields.

SEC-003: Non-boolean success flag.
Fix: Require an exact boolean.

SEC-004: Missing upload data.
Fix: Validate success response data.

SEC-005: Missing report URI.
Fix: Validate expected URI.

SEC-006: Incorrect report URI.
Fix: Compare with configured bucket and report key.

SEC-007: Unsupported persistence status.
Fix: Allow only recognized statuses.

SEC-008: Missing failure details.
Fix: Validate failure error contract.

SEC-009: Unexpected local storage exception.
Fix: Return a sanitized outcome_unknown response.

SEC-010: Unexpected storage router exception.
Fix: Add an exception boundary in incident manager.

SEC-011: Null persistence response.
Fix: Validate persistence response type and fields.

SEC-012: Incorrect storage backend.
Fix: Compare response backend with configured mode.

SEC-013: Unsafe local path conversion.

Observed failure:
RuntimeError escaped from str(saved_path).

Root cause:
Path conversion occurred inside a try-else block,
outside the protected exception handling.

A duplicate broad exception handler was also present.

Fix:
Remove the duplicate handler and protect path
conversion using a dedicated try-except block.

Verification:
Targeted regression passed.
All 15 local router tests passed.
Full regression at that checkpoint: 1414 passed.

Final Day 36 regression: 1591 passed.

## Development guard

A repeated source modification command was rejected
because its expected source hash no longer matched.

This protected the project from accidental duplicate
modifications.

## Interview questions and answers

### What is Amazon S3?

An object storage service used to store files such as
JSON incident reports.

### Why use conditional uploads?

To prevent an existing incident report from being
accidentally overwritten.

### What is SSE-S3?

Server-side encryption managed by Amazon S3.

### What is pagination?

Retrieving large result sets in smaller pages.

### Why limit pagination?

To control request count, latency and resource usage.

### What is a storage router?

A component that selects the storage backend according
to application configuration.

### What is outcome_unknown?

A status indicating that the application cannot safely
confirm whether persistence succeeded.

### Why separate investigation and persistence status?

An investigation may succeed even if saving its report
fails. Separate statuses preserve that distinction.

### What is mocking?

Replacing external dependencies with controlled
simulated responses during testing.

### What is branch coverage?

A measurement of whether alternative execution paths
in conditional statements have been exercised.

### Does 100 percent coverage guarantee no bugs?

No. Coverage measures executed code, not every possible
input, security property or production condition.

### How did you protect sensitive information?

By validating identifiers, redacting recognized
credential patterns, restricting report keys and
returning sanitized errors.

### How did you control cloud costs?

By using local tests and simulated AWS clients instead
of repeatedly calling live cloud services.

### What did you achieve on Day 36?

Implemented secure local and S3 report persistence,
resolved 13 identified defensive findings, added 575
permanent tests and reached 1591 passing tests with
99 percent reported application coverage.
