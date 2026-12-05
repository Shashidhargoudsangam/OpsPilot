# Final Testing Report

## Automated Regression

- Tests passed: 1,684.
- Application statement and branch coverage: 97%.
- Coverage scope: app package.
- Dependency consistency: passed.
- Day 39 vulnerability audit: 53 distributions inspected,
  zero known vulnerabilities reported at audit time.

## Reproduction

    python -m pip install -r requirements-dev.txt
    python -m pytest --cov=app --cov-branch --cov-report=term-missing -q
    python -m pip check

## Live Verification

| Test | Result |
|---|---|
| Dashboard health endpoint | Passed |
| Localhost-only binding | Passed |
| Ollama connectivity | Passed |
| Real AI investigation | Passed |
| Evidence collection | 4 items |
| AI confidence | Medium |
| Supporting evidence | 3 items |
| Recommendations | 5 |
| Report persistence | Passed |
| Report retrieval | Passed |
| Directory permissions | 0700 |
| File permissions | 0600 |

## Observed Monitoring Results

- Total operations: 3.
- Investigations: 2.
- Completed investigations: 2.
- Failed investigations: 0.
- Reports saved: 2.
- Storage failures: 0.
- Average investigation latency: 55.09532 seconds.
- P95 investigation latency: 57.41635 seconds.

## Scope

The monitoring sample contains only two investigations.
Coverage is not equivalent to correctness or security.
AWS service integrations are mock-tested.
Live cloud verification remains outstanding.
