# Day 23 — Live Hybrid AI Performance Evaluation

## 1. Objective

Evaluate the real-world performance of Qwen3 and Llama 3.2
using Ollama and verify OpsPilot's hybrid model routing
and fallback mechanism.

## 2. Environment

- Operating System: macOS
- Python: 3.12.16
- AI Runtime: Ollama
- Primary models evaluated:
  - qwen3:latest
  - llama3.2:3b
- Incident: BENCH-001 — Database Connection Failure
- Severity: High
- Temperature: 0

## 3. Individual Model Evaluation

Both models were evaluated using the same incident,
prompt structure, and supplied evidence.

### Qwen3

Three live runs:

| Run | Response Time |
|---|---:|
| 1 | 35.517 seconds |
| 2 | 39.553 seconds |
| 3 | 32.387 seconds |

Average response time: 35.819 seconds.

- Schema validity: 100%
- Evidence grounding: 100%
- Unsupported evidence: 0
- First run used all three supplied evidence items.
- Confidence: Medium.

### Llama 3.2

Three live runs:

| Run | Response Time |
|---|---:|
| 1 | 6.930 seconds |
| 2 | 5.965 seconds |
| 3 | 2.939 seconds |

Average response time: 5.278 seconds.

- Schema validity: 100%
- Evidence grounding: 100%
- Unsupported evidence: 0
- First run used two of the three supplied evidence items.
- Confidence: Medium.

## 4. Performance Comparison

| Metric | Qwen3 | Llama 3.2 |
|---|---:|---:|
| Average response time | 35.819 s | 5.278 s |
| Schema validity | 100% | 100% |
| Evidence grounding | 100% | 100% |
| Number of runs | 3 | 3 |

Llama was approximately 6.79 times faster than Qwen3
in this three-run experiment.

These results apply only to BENCH-001 and should not
be generalized to all incident types.

The sample size is small. Further testing across
different incident categories is required.

## 5. Hybrid Primary Model Verification

Test incident: DAY23-HYBRID-001

Severity: High.

The production model selector selected:

- Primary: qwen3:latest
- Fallback: llama3.2:3b

Observed execution:

1. Qwen3 was selected as the primary model.
2. Ollama returned HTTP 200.
3. The response passed Pydantic validation.
4. Evidence grounding passed.
5. OpsPilot returned the investigation successfully.
6. The fallback was not required.

Result: PASS.

## 6. Real Fallback Verification

Test incident: DAY23-FALLBACK-001

A temporary test-only routing override selected a
deliberately nonexistent primary model:

opspilot-model-does-not-exist:latest

Fallback model:

llama3.2:3b

Observed execution:

1. Ollama returned HTTP 404 because the primary model
   was unavailable.
2. OpsPilot caught the model error.
3. The application logged the primary model failure.
4. OpsPilot attempted the fallback model.
5. Llama returned HTTP 200.
6. Pydantic validation passed.
7. Evidence grounding passed.
8. The fallback investigation was returned successfully.

Result: PASS.

The routing override was performed in a temporary Python
process. No production source file was modified.

## 7. Regression Testing

Command:

pytest --cov=app --cov-report=term-missing

Results:

- Tests collected: 91
- Tests passed: 91
- Tests failed: 0
- Application statements: 223
- Missing statements: 0
- Application coverage: 100%
- Execution time: 0.66 seconds

All 10 application modules achieved 100% coverage.

## 8. Key Findings

1. Both models generated structurally valid investigations.
2. Both models respected the supplied evidence in all
   three BENCH-001 runs.
3. Llama demonstrated substantially lower latency in
   this experiment.
4. Qwen3 successfully handled the high-severity primary
   investigation.
5. The hybrid fallback mechanism recovered from a real
   Ollama model-not-found error.
6. The existing regression suite remained fully passing.

## 9. Limitations

- Only one incident scenario was used for repeated
  performance comparison.
- Three runs per model are insufficient for broad
  performance conclusions.
- Response time can vary with model loading, caching,
  system resources, and execution conditions.
- Evidence grounding and keyword coverage do not prove
  that a diagnosis is factually correct.
- The fallback test used a deliberately unavailable
  model, not a real hardware or Ollama service outage.
- The fallback test used a temporary routing override;
  normal production routing was not changed.

## 10. Conclusion

Day 23 successfully demonstrated live model evaluation,
hybrid primary model execution, and real fallback recovery.

Both models achieved 100% schema validity and evidence
grounding across the three BENCH-001 runs.

The full application regression suite passed all 91 tests
with 100% application code coverage.

Further multi-scenario evaluation is recommended before
making broader model-selection decisions.
