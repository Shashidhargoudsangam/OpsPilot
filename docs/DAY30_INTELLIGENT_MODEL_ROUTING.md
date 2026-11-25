# Day 30 - Intelligent AI Model Routing

Date: 2026-11-25
Project: OpsPilot
Phase: AI Intelligence and Reliability

## 1. Objective

Implement a traceable, configurable and fault-tolerant
AI model routing system using local Ollama models.

The objective is to balance investigation latency,
response detail, reliability and computational usage.

## 2. Implemented Features

- Structured immutable RoutingDecision dataclass.
- Four configurable routing modes.
- Severity-based automatic model selection.
- Explicit fast and deep investigation modes.
- Backward-compatible legacy routing.
- Deterministic no-evidence handling.
- Controlled primary and fallback execution.
- Structured routing decision logging.
- Input validation.
- Pydantic response validation.
- Evidence grounding validation.

## 3. Local AI Models

| Model | Size | Responsibility |
|---|---|---|
| llama3.2:3b | 2.0 GB | Rapid investigation |
| qwen3:latest | 5.2 GB | Detailed investigation |

Ollama version: 0.40.18

Both models execute locally without paid API usage.

## 4. Routing Policy

| Mode | Severity | Primary | Fallback |
|---|---|---|---|
| Legacy | Critical | Qwen | Llama |
| Legacy | High | Qwen | Llama |
| Legacy | Medium | Llama | Qwen |
| Legacy | Low | Llama | Qwen |
| Auto | Critical | Llama | Qwen |
| Auto | High | Qwen | Llama |
| Auto | Medium | Llama | Qwen |
| Auto | Low | Llama | Qwen |
| Fast | All | Llama | Qwen |
| Deep | All | Qwen | Llama |

No-evidence requests skip AI execution.

Legacy remains the default mode for backward compatibility.

## 5. Structured Routing Decision

The RoutingDecision dataclass contains:

- severity
- mode
- evidence_count
- primary_model
- fallback_model
- reason
- requires_llm

The dataclass is immutable to prevent accidental
modification after the routing decision is created.

## 6. Architecture

Incoming Incident
    |
    v
Evidence Availability Check
    |
    +-- No Evidence --> Deterministic Response
    |
    v
Intelligent Model Router
    |
    v
Primary Model Execution
    |
    v
Response Validation
    |
    +-- Failure --> Fallback Model
    |                   |
    |                   v
    |              Response Validation
    |                   |
    |                   +-- Failure --> Controlled Error
    |                   |
    v                   v
Structured Investigation Result

## 7. Automated Testing

| Category | Tests Passed |
|---|---:|
| Previous regression suite | 176 |
| Intelligent routing unit tests | 35 |
| AI routing integration tests | 21 |
| Total new tests | 56 |
| Final regression suite | 232 |

Test suite growth: 31.82 percent.

Full regression execution time: 0.31 seconds.

Coverage execution time: 0.59 seconds.

### Integration Test Categories

| Category | Passed |
|---|---:|
| Primary model execution | 4 |
| Fallback recovery | 4 |
| Double model failure | 4 |
| No-evidence handling | 4 |
| Validation-based fallback | 2 |
| Routing decision logging | 1 |
| Invalid routing mode | 1 |
| Legacy compatibility | 1 |
| Total | 21 |

All integration tests use mocked Ollama responses.

## 8. Application Coverage

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| ai_investigator.py | 74 | 0 | 100% |
| incident_manager.py | 11 | 0 | 100% |
| investigator.py | 10 | 0 | 100% |
| log_tools.py | 12 | 0 | 100% |
| logger.py | 20 | 0 | 100% |
| model_selector.py | 50 | 0 | 100% |
| models.py | 35 | 0 | 100% |
| report_generator.py | 9 | 0 | 100% |
| report_storage.py | 49 | 0 | 100% |
| Total | 270 | 0 | 100% |

Coverage refers to application statement coverage,
not complete branch or behavioural coverage.

## 9. Real AI Experiment

Incident ID: INC-REAL-030

Service: payment-service

Severity: critical

Supplied evidence:

- ERROR payment-service Database connection failed
- ERROR payment-service Connection pool exhausted
- ERROR payment-service HTTP 500 returned

The same incident and evidence were supplied to
both routing modes.

### Observed Results

| Metric | Auto - Llama | Deep - Qwen |
|---|---:|---:|
| Execution time (seconds) | 5.531 | 39.511 |
| Evidence supplied | 3 | 3 |
| Evidence cited | 2 | 3 |
| Evidence utilization | 66.67% | 100% |
| Recommendations | 2 | 4 |
| AI-reported confidence | Low | Medium |
| Unsupported evidence | 0 | 0 |
| Schema validation | Passed | Passed |
| Evidence grounding | Passed | Passed |
| Model attempts | 1 | 1 |
| Fallback required | No | No |
| Paid API cost | INR 0 | INR 0 |

Qwen took approximately 7.14 times as long as
Llama in this experiment.

### Llama Investigation

Hypothesis:
Connection pool exhaustion due to a database
connection failure.

Recommendations:

- Verify database connection status.
- Check connection pool size and configuration.

Confidence: Low.

### Qwen Investigation

Hypothesis:
Database connection failures caused by an exhausted
connection pool, resulting in HTTP 500 errors.

Recommendations:

- Monitor and adjust connection pool size.
- Investigate database performance metrics.
- Implement circuit breaker patterns.
- Verify database availability and health checks.

Confidence: Medium.

### Interpretation

Llama provided faster initial incident triage.

Qwen cited more evidence and provided broader
troubleshooting recommendations.

The models proposed different causal directions
between database failure and pool exhaustion.

Neither root cause was independently confirmed.

## 10. No-Evidence Verification

Incident ID: INC-NO-EVIDENCE-030

| Mode | Requires LLM | Ollama Calls | Time (ms) |
|---|---|---:|---:|
| Legacy | False | 0 | 0.780 |
| Auto | False | 0 | 0.040 |
| Fast | False | 0 | 0.027 |
| Deep | False | 0 | 0.024 |

All four modes passed.

The Ollama entry point was mocked to detect
unexpected AI execution.

The router and investigator were verified separately.

The deterministic response contains:

- Insufficient-evidence hypothesis.
- Empty supporting evidence.
- Three evidence-collection recommendations.
- Low confidence.
- Explicit uncertainty.

## 11. Engineering Decisions

- Preserve legacy routing as the default.
- Prioritize fast triage for critical auto-mode incidents.
- Prioritize detailed analysis for high-severity
  auto-mode incidents.
- Allow explicit fast and deep investigation modes.
- Limit execution to one primary and one fallback attempt.
- Reject malformed AI responses.
- Reject unsupported evidence.
- Avoid AI execution when evidence is unavailable.
- Use local models to avoid paid API charges.

The policy is informed by Day 29 benchmarking,
but remains a manually defined rule-based policy.

## 12. Testing and Debugging Journal

Issue 1:
Shell commands were accidentally pasted into
a Python editor.

Resolution:
Verified benchmark files on disk were unchanged
and confirmed the existing regression suite passed.

Issue 2:
Python code was accidentally pasted directly into
the zsh terminal, causing an incomplete shell prompt.

Resolution:
Exited using Control+C and switched to complete
terminal-compatible Python heredoc commands.

Issue 3:
Risk of duplicate test insertion or invalid syntax.

Resolution:
Used source assertions and a compile check before
writing the final integration test batch.

Final observed regression result:
232 tests passed with no test failures.

Tracked Git diff whitespace check passed.

## 13. Current Limitations

- Routing is rule-based rather than learned.
- Evidence count is used to detect empty evidence,
  not to estimate investigation complexity.
- No explicit confidence-based escalation is implemented.
- No explicit application-level inference timeout was added.
- Intelligent routing is configurable at the investigator
  level; the incident manager still uses legacy defaults.
- The no-evidence investigator branch bypasses routing-mode
  validation and structured routing decision logging.
- Real fallback failures were not induced in today's
  live Ollama experiments.
- Today's latency comparison uses one execution per model.
- Model-loading overhead may influence execution times.
- Evidence utilization does not prove diagnostic accuracy.
- AI-reported confidence is not a calibrated probability.
- Statement coverage does not guarantee complete correctness.
- Local execution avoids paid API fees but still consumes
  hardware resources and electricity.

## 14. Interview Preparation

Q1. What is intelligent model routing?

Selecting an appropriate AI model according to
incident severity, investigation mode and evidence
availability using a traceable routing policy.

Q2. Why use two AI models?

To balance rapid incident triage against more
detailed investigation and provide fallback capability.

Q3. How does fault tolerance work?

The system attempts the primary model first.
If execution or validation fails, it attempts the
fallback model. If both fail, it raises a controlled error.

Q4. How do you prevent unsupported AI evidence?

Every cited evidence item is compared against
the original supplied evidence. Unsupported items
cause the response to be rejected.

Q5. Why skip AI execution without evidence?

A model cannot reliably investigate an incident
without supporting information. A deterministic
response avoids unnecessary inference and unsupported
diagnostic conclusions.

Q6. Why preserve legacy routing?

To maintain backward compatibility while introducing
new routing capabilities incrementally.

Q7. Does 100 percent coverage guarantee correctness?

No. Statement coverage measures executed statements,
not every possible input, branch or system behaviour.

Q8. What is the difference between severity and confidence?

Severity represents incident impact.
Confidence represents the model's reported certainty
about its investigation hypothesis.

## 15. Files Changed

- app/model_selector.py
- app/ai_investigator.py
- test_intelligent_routing.py
- test_ai_routing.py
- docs/DAY30_INTELLIGENT_MODEL_ROUTING.md

## 16. Completion Status

Implementation: Completed.
Automated testing: Completed.
Real auto-mode execution: Passed.
Real deep-mode execution: Passed.
No-evidence verification: Passed.
Documentation: Created.
Final Git commit: See repository history.
