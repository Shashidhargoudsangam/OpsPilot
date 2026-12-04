# Day 39 - Security Hardening and DevSecOps

## Objective

Reduce application security risks while maintaining
existing functionality and zero additional expenditure.

## Baseline

- Day 38 commit: 0bb964d
- Existing tests: 1644
- Application coverage: 97 percent

## Implemented Security Controls

1. Private runtime directories with mode 0700.
2. Private runtime files with mode 0600.
3. File ownership validation.
4. Symbolic link rejection.
5. Hard link rejection.
6. Non-regular file rejection.
7. Nonblocking file opening.
8. Exclusive report creation.
9. Bounded local report reads of 256 KiB.
10. JSON object structure validation.
11. Unsafe report skipping during listing.
12. Private rotating monitoring logs.
13. Additional API token redaction.
14. Explicit localhost dashboard binding.
15. Explicit CORS and XSRF protection.
16. Restrictive startup umask.
17. Dependency vulnerability auditing.

## Security Architecture

    User input
        |
    Dashboard validation
        |
    Evidence sanitization
        |
    AI investigation
        |
    Validated report
        |
    Secure storage
        |
    Protected operational monitoring

## Security Findings and Risk Register

### SEC-014: Local report symbolic links

Status: Mitigated for tested local operations.

Control:
Use no-follow file-opening flags and validate
file type, ownership and hard link count.

### SEC-015: Monitoring file symbolic links

Status: Mitigated for tested local operations.

Control:
Use private file opening for monitoring reads
and rotating log writes.

### SEC-016: Environment file permissions

Status: Not applicable to current runtime.

The .env file was absent during final verification.
Environment files remain excluded from Git.

### SEC-017: Runtime permissions

Status: Verified.

- logs directory: 0700
- reports directory: 0700
- application log: 0600
- operational log: 0600
- demonstration report: 0600

### SEC-018: Dashboard network exposure

Status: Configuration hardened.

Bind the application to 127.0.0.1.
Enable CORS and XSRF protection.

Actual network binding after these changes
requires final deployment verification.

### SEC-019: Malformed monitoring records

Status: Existing validation retained.

Malformed and unsafe monitoring records
are excluded from valid operational history.

### SEC-020: Telemetry failures

Status: Existing defensive boundary retained.

Telemetry recording failures should not
interrupt normal incident processing.

### SEC-021: Dependency vulnerabilities

Status: No known vulnerabilities reported
by the completed point-in-time scan.

### SEC-022: IAM permissions

Status: Open verification item.

Local IAM templates exist.
Live AWS permissions were not verified today.

### SEC-023: Sensitive information exposure

Status: Partially mitigated.

Extended redaction for GitHub, Google API
and OpenAI-style token patterns.

Pattern-based redaction cannot guarantee
detection of every possible secret.

### SEC-024: Excessive report read size

Status: Mitigated.

Local report reads are limited to 256 KiB.
Equivalent limits on all legacy write paths
remain a future improvement.

### SEC-025: Malformed JSON reports

Status: Mitigated for tested cases.

Reject invalid encoding, oversized content,
malformed JSON and non-object JSON structures.

## Dependency Vulnerability Audit

Date: 2026-12-04

Scanner: pip-audit 2.10.1

- Installed distributions: 53
- Dependencies reported: 53
- Vulnerability findings: 0
- Skipped dependencies: 0
- Scanner exit code: 0
- Dependency compatibility: Passed
- Project dependencies modified: No
- Temporary scanner environment removed: Yes

This audit covers known dependency advisories
available to the scanner at execution time.

It does not prove that the application is
free from all security vulnerabilities.

## Automated Testing

- Baseline tests: 1644
- New security test cases: 40
- Total passing tests: 1684
- Failed tests: 0
- Regression runtime: 5.48 seconds
- Application coverage: 97 percent
- Runtime security coverage: 95 percent
- Report storage coverage: 99 percent
- Evidence security coverage: 99 percent
- Observability coverage: 86 percent
- Monitoring UI coverage: 69 percent

## Debugging Journal

### BUG-D39-001

Error:
DID NOT RAISE PermissionError

Affected tests:
- test_file_open_failure
- test_legacy_report_open_failure

Root cause:
The existing tests mocked Path.open.
The new storage implementation uses
the open_private_file security wrapper.

Solution:
Update the mock targets to the new wrapper.

Verification:
Both corrected tests passed.
The complete regression passed.

Tests removed: 0
Assertions weakened: 0

## Interview Preparation

1. What is DevSecOps?

   Integrating security into every stage
   of software development and operations.

2. What is a vulnerability?

   A weakness that could be exploited.

3. What is an attack surface?

   The collection of possible entry points
   into an application or system.

4. What is the principle of least privilege?

   Granting only the permissions required
   to perform a particular task.

5. What does permission 0700 mean?

   The owner has read, write and execute
   permissions; group and others have none.

6. What does permission 0600 mean?

   The owner has read and write permissions;
   group and others have none.

7. What is a symbolic link?

   A filesystem reference to another path.

8. Why reject unsafe symbolic links?

   They can redirect file operations
   to unintended locations.

9. What is a hard link?

   Another directory entry referring
   to the same underlying file.

10. Why reject multiply linked runtime files?

    To reduce unintended access or modification
    through alternative file names.

11. What is O_NOFOLLOW?

    A file-opening flag that prevents following
    a symbolic link at the final path component.

12. What is exclusive file creation?

    Creating a file only when it does not
    already exist.

13. What is secret redaction?

    Replacing recognized sensitive information
    with a safe placeholder.

14. Why limit JSON report size?

    To reduce excessive memory consumption
    during report retrieval.

15. What is CORS?

    Browser-enforced cross-origin access control.

16. What is XSRF?

    Cross-site request forgery, where a browser
    is induced to submit an unintended request.

17. Why bind Streamlit to localhost?

    To reduce network exposure when production
    authentication is not implemented.

18. What is dependency vulnerability scanning?

    Checking package versions against
    known security advisories.

19. What is the difference between pip check
    and pip-audit?

    pip check verifies dependency compatibility.
    pip-audit checks known dependency vulnerabilities.

20. How did you fix the Day 39 regression?

    Updated obsolete file-opening mocks
    while preserving their original assertions.

## Remaining Limitations

- Single-user local deployment security model.
- No complete protection against concurrent
  filesystem manipulation.
- Hostile ancestor directories are not fully addressed.
- Legacy application logging is not fully hardened
  against concurrent path replacement.
- Legacy application log growth remains unbounded.
- Secret redaction is pattern-based.
- No production authentication or authorization.
- No comprehensive penetration testing.
- Dependency audit is point-in-time.
- Some application branches remain untested.
- Live AWS IAM permissions remain unverified.
- Live cloud integration remains unverified.
- Local dashboard network binding requires
  final deployment verification.

## Cost Control

- New AWS resources: 0
- Live AWS requests during Day 39: 0
- Paid security services: 0
- Permanent scanner dependencies added: 0
- AWS plan upgrade: No

## Conclusion

Day 39 implemented and tested additional
local application security controls.

The application is ready for final project
validation, subject to the documented limitations.
