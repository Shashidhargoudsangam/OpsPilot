# Day 38 - Monitoring and Observability

## Objective

Implement local operational monitoring without
additional dependencies or paid cloud resources.

## Baseline

- Day 37 commit: f6859bb
- Existing automated tests: 1608
- Existing application coverage: 99%

## Implementation

- app/observability.py
- app/monitoring_ui.py
- Instrumented dashboard service operations
- Structured JSON operational events
- Unique operation correlation identifiers
- Monotonic performance timing
- Bounded rotating event logs
- Investigation and persistence counters
- Average and nearest-rank p95 latency
- Local health checks
- Streamlit monitoring panel
- Advisory warning thresholds

## Architecture

    Streamlit dashboard
            |
    Dashboard service
            |
    Investigation and storage pipeline
            |
    Observability decorator
            |
    Rotating JSON event logs
            |
    Metrics aggregation
            |
    Monitoring dashboard

## Monitoring Storage

Runtime event file:

    logs/operations.jsonl

Configuration:

- Maximum file size: 1 MiB
- Backup files: 3
- Maximum retained files: 4
- Metrics window: latest 1000 valid events
- Runtime logs excluded from Git

## Operational Event Fields

- UTC timestamp
- Correlation ID
- Operation
- Execution mode
- Outcome
- Persistence status
- Duration in milliseconds
- Evidence count

Incident summaries, raw evidence, credentials
and AI-generated report text are excluded
from the operational event schema.

## Automated Testing

Initial verified Day 38 results:

- Existing tests: 1608
- New monitoring tests: 36
- Total passing tests: 1644
- Failed tests: 0
- Combined application coverage: 97%
- Observability module coverage: 85%
- Monitoring UI coverage: 69%
- Initial regression runtime: 6.74 seconds

Test telemetry is isolated from normal
dashboard operational history.

## Manual Demonstration

Incident: INC-DAY38-DEMO-001

Service: payment-service

Severity: high

Execution mode: local

Observed results:

- Investigation completed
- Evidence collected: 4
- Report saved successfully
- AI confidence: medium
- Recorded investigations: 1
- Completion rate: 100 percent
- Average latency: 52.77 seconds
- p95 latency: 52.77 seconds
- Failed investigations: 0
- Rejected investigations: 0
- Reports saved: 1
- Storage problems: 0
- Application status: running
- Project directory: writable
- Ollama endpoint: reachable
- Available disk: 87.41 GiB
- AWS health: not checked

The demonstration uses sample incident logs,
not a real production outage.

## Debugging and Engineering Journal

### OBS-001: Test telemetry contamination

Risk:
Automated tests could pollute real operational
monitoring records.

Solution:
Use temporary monitoring files and mock telemetry
for existing dashboard service tests.

Verification:
The initial post-test operational event count
was zero.

### OBS-002: Monitoring failure isolation

Risk:
A logging failure could interrupt an otherwise
successful incident investigation.

Solution:
Use a defensive telemetry recording boundary.

Verification:
Automated tests simulate a recording failure
and confirm the original result is preserved.

### OBS-003: Unbounded log growth

Risk:
Continuous event recording could exhaust disk space.

Solution:
Use rotating logs with bounded file size
and backup count.

Verification:
Automated log rotation tests passed.

### OBS-004: Misleading success metrics

Risk:
Successful investigations could hide storage failures.

Solution:
Track investigation and persistence independently.

Verification:
Automated tests confirm completed investigations
can coexist with storage failures.

### OBS-005: Single-point latency chart

Observation:
The live demonstration contains one investigation,
so the line chart does not show a useful trend.

Status:
Known presentation limitation.

### OBS-006: Investigation latency

Observation:
The demonstration took approximately 52.77 seconds.

Status:
Performance optimization opportunity.
Component-level timing has not been measured.

## Interview Preparation

1. What is monitoring?
   Tracking application health and performance.

2. What is observability?
   Understanding internal application behavior
   using externally available signals.

3. What are the three pillars of observability?
   Logs, metrics and traces.

4. What is structured logging?
   Recording events using consistent,
   machine-readable fields.

5. Why use JSON logs?
   They simplify parsing, filtering and aggregation.

6. What is log rotation?
   Limiting log growth by rotating files
   and retaining bounded backups.

7. What is a correlation ID?
   An identifier used to associate records
   with an operation.

8. What is latency?
   Time taken to complete an operation.

9. Why use time.perf_counter?
   It provides a monotonic high-resolution clock
   for measuring elapsed time.

10. What is p95 latency?
    The nearest-rank value at or below which
    approximately 95 percent of measurements fall.

11. Why separate investigation and storage metrics?
    An investigation may complete even when
    persistence fails.

12. What is a health check?
    A check of a component's availability
    or operational condition.

13. Why isolate test telemetry?
    To prevent synthetic events from corrupting
    real operational metrics.

14. Why use bounded metrics windows?
    To limit processing and memory consumption.

15. Why should telemetry failures be nonfatal?
    Monitoring should not unnecessarily interrupt
    the application's primary operations.

16. What is the difference between a warning
    and an automated alert?
    A warning is displayed to an operator;
    an automated alert actively delivers a notification.

17. Is Ollama connectivity proof of model readiness?
    No. Endpoint availability does not establish
    that every model is loaded or working.

18. Does 100 percent completion prove reliability?
    No. Reliability requires representative
    measurements over sufficient workloads.

19. Does OpsPilot implement distributed tracing?
    No. It currently records operation-level
    correlation identifiers.

20. How does OpsPilot protect monitoring data?
    It uses allowlisted operational fields
    and excludes raw incident content.

## Operational Thresholds

- Completion rate below 80 percent,
  with at least five investigations
- p95 latency above 60 seconds
- Available disk space below 2 GiB
- Investigation failures and rejected requests
- Report persistence problems

Thresholds are advisory defaults,
not production service-level objectives.

## Known Limitations

- Monitoring is local and refresh-based.
- Metrics describe retained events, not lifetime totals.
- Pre-instrumentation reports are not counted.
- Actions rejected before the service layer
  are not captured.
- Full distributed tracing is not implemented.
- Log rotation targets single-process deployment.
- Telemetry failures can result in missing events.
- Directory access is not a complete storage test.
- Ollama connectivity is not full model readiness.
- One investigation is insufficient for reliability claims.
- Some monitoring branches remain untested.
- Manual report listing and retrieval telemetry
  were not confirmed by the demonstration screenshot.
- Live AWS monitoring and cloud deployment
  remain unverified.

## Cost Control

- New packages installed: 0
- New AWS resources provisioned: 0
- No paid monitoring services introduced.
- No automatic AWS health requests.

## Launch

    OPSPILOT_MODE=local bash scripts/start_opspilot.sh

Open the dashboard, submit an incident,
refresh monitoring metrics and check local health.
