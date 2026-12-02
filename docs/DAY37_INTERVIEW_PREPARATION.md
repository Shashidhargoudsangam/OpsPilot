# Day 37 - Interview Preparation

## 1. What is application deployment?

Making an application available in an execution
environment where users can access its features.

## 2. What is application integration?

Connecting independent application components
so they operate as one complete system.

## 3. Why did OpsPilot use Streamlit?

Streamlit provides a Python-based web interface
without requiring a separate frontend framework.

## 4. What is a service layer?

A layer between the user interface and backend
that coordinates application operations.

## 5. Why separate dashboard and backend logic?

To improve maintainability, reuse, testability
and separation of responsibilities.

## 6. What is a health check?

A lightweight request used to verify whether
an application server is responding.

## 7. What does HTTP 200 mean?

The HTTP request was processed successfully.

## 8. What is a smoke test?

A basic verification that essential application
functionality works after deployment.

## 9. What is regression testing?

Running existing tests to detect whether new
changes have broken previous functionality.

## 10. Why bind the server to localhost?

To restrict direct network access to the local
machine during development.

## 11. What are CORS and XSRF protections?

CORS controls permitted cross-origin browser
requests. XSRF protection helps prevent unwanted
requests initiated from another website.

## 12. Why use environment variables?

To configure application behavior without
hardcoding environment-specific values.

## 13. Why require explicit cloud approval?

To avoid unintended cloud operations and reduce
accidental AWS resource consumption.

## 14. What is the difference between local and
hybrid execution?

Local mode uses local evidence and JSON storage.
Hybrid mode uses CloudWatch and S3 while AI
investigation remains local.

## 15. Why mock AWS during automated testing?

To test behavior without requiring live AWS
credentials, infrastructure or cloud spending.

## 16. Does a passing health check prove that
the entire application works?

No. It verifies server responsiveness.
Functional tests are also required.

## 17. Is OpsPilot publicly deployed?

No. Day 37 verified a local Streamlit deployment.
Public hosting and live cloud operations remain
unverified.

## Debugging and testing journal

### Implementation results

- Initial readiness audit: passed.
- Existing backend preserved.
- Dashboard integration tests: 17 passed.
- Full regression: 1608 passed.
- HTTP deployment smoke test: passed.
- Dependency conflicts: none reported.
- Test failures during implementation: none reported.

### Architectural issue resolved

Problem:
The legacy dashboard called process_incident
instead of the configured routed pipeline.

Solution:
Introduced a dashboard service and connected it
to process_routed_incident.

Verification:
Mocked local and hybrid forwarding tests passed.

### Cloud safety

Problem:
Automatic cloud access could consume credits
during dashboard refreshes.

Solution:
Require explicit approval and user-triggered
actions before creating cloud clients.

Verification:
Unapproved client creation, submission, listing
and retrieval tests passed.

### Remaining verification

Live AWS operations, real AI inference through
the dashboard and production hosting still
require separate verification.
