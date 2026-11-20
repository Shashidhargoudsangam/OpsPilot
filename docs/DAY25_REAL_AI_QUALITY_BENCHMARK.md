# Day 25 — Real AI Investigation Quality Benchmarking

## Objective

Integrate the Day 24 quality evaluator with real Ollama
investigations and compare Llama 3.2 with Qwen 3.

## Implementation

Created benchmarks/quality_benchmark.py.

The module:
- Executes an existing benchmark scenario.
- Evaluates valid investigations using the quality evaluator.
- Separates deterministic no-evidence baselines from LLM runs.
- Avoids scoring failed or invalid AI responses.

Added four integration tests covering:
1. Deterministic no-evidence baseline.
2. Successful mocked AI investigation.
3. Ollama execution failure.
4. Invalid AI response schema.

## Real AI Benchmark Results

| Scenario | Model | Time (s) | Quality |
|---|---|---:|---:|
| BENCH-001 Database | Llama | 6.162 | 90.00 |
| BENCH-001 Database | Qwen | 37.718 | 100.00 |
| BENCH-002 HTTP 500 | Llama | 6.289 | 73.34 |
| BENCH-002 HTTP 500 | Qwen | 37.559 | 92.50 |
| BENCH-003 Timeout | Llama | 6.386 | 76.67 |
| BENCH-003 Timeout | Qwen | 45.633 | 92.50 |
| BENCH-004 Memory | Llama | 7.094 | 90.00 |
| BENCH-004 Memory | Qwen | 54.626 | 78.00 |

## Average Results

Llama:
- Average quality: 82.50/100
- Average response time: 6.483 seconds

Qwen:
- Average quality: 90.75/100
- Average response time: 43.884 seconds

Llama was approximately 6.77 times faster based on
the ratio of average response times.

All eight real investigations:
- Passed schema validation.
- Passed evidence citation grounding.
- Had zero unsupported evidence citations.

These are single-run measurements from four scenarios.
They are not statistically reliable model rankings.

## Important Findings

### BENCH-001
Qwen cited all three evidence items.
Llama cited two of three.

### BENCH-002
Llama suggested high concurrent request volume without
direct supporting evidence. It acknowledged uncertainty.

Qwen more closely tied its hypothesis to database query
execution failures.

### BENCH-003
Llama repeated the message queue delay observation as
its root-cause hypothesis.

Qwen connected queue delays, worker response times,
and notification timeouts.

### BENCH-004
Both models cited all supplied evidence.

Qwen proposed memory leaks or insufficient memory
allocation as possibilities, but neither was confirmed.

Qwen reported high confidence despite uncertainty
about the underlying cause.

## Quality Evaluator Limitations

1. Evidence grounding validates cited evidence, not
   every claim made in a hypothesis.

2. Keyword matching can miss relevant synonyms.

3. Actionability scoring depends on a limited list
   of recognized action verbs.

4. A high quality score does not prove diagnostic
   correctness.

5. The current quality gate checks unsupported evidence
   citations; it is not a comprehensive safety or
   diagnostic accuracy gate.

6. BENCH-005 is deterministic and must not be included
   in real LLM quality or latency averages.

7. The no-evidence baseline scored 30/100 because
   the uncertainty heuristic did not recognize
   "No evidence was supplied." as complete uncertainty.
   This is a heuristic limitation, not an integration error.

## Testing and Verification

Command:

pytest --cov=app --cov=benchmarks --cov-report=term-missing

Results:
- 126 tests passed.
- 0 tests failed.
- 99% combined measured statement coverage.
- 100% app coverage.
- 100% quality benchmark module coverage.
- 100% quality evaluator module coverage.

Remaining uncovered statements:
- benchmarks/benchmark_analysis.py:212
- benchmarks/benchmark_runner.py:240

## Interview Explanation

I developed an AI investigation quality benchmarking
pipeline that evaluates actual local LLM outputs.

I compared Llama 3.2 and Qwen 3 across four incident
scenarios, measuring latency, evidence utilization,
recommendation actionability, uncertainty completeness,
and hypothesis keyword relevance.

I used schema validation and evidence citation checks
to reject invalid or unsupported outputs.

I also documented limitations of heuristic evaluation,
including unsupported hypotheses, keyword sensitivity,
and confidence calibration.

The results provided preliminary evidence supporting
a hybrid model strategy that balances response time
and investigation detail.

## Future Improvements

- Evaluate multiple runs per scenario.
- Improve action verb recognition.
- Add semantic hypothesis assessment.
- Detect unsupported claims inside hypotheses.
- Add confidence calibration checks.
- Improve no-evidence uncertainty scoring.
- Export benchmark results to structured JSON or CSV.
