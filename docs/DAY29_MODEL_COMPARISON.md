# Day 29 - AI Model Comparison and Benchmark Robustness

Date: November 24, 2026
Project: OpsPilot - AI Incident Response Agent

## 1. Objectives

- Improve benchmark fault tolerance.
- Expand CSV reporting with diagnostic information.
- Compare AI models across incident scenarios.
- Integrate scenario comparison into the CLI.
- Evaluate real local AI model performance.
- Preserve historical benchmark reports.

## 2. Implemented Features

### Enhanced CSV Export

Expanded the CSV exporter from 7 to 14 columns.

New fields:

- repeat_number
- title
- response_time_seconds
- evidence_grounded
- unsupported_evidence_count
- quality_gate_passed
- validation_error

Missing optional values are exported as empty fields.
Zero unsupported evidence remains distinguishable from
unknown unsupported evidence.

### Exception Isolation

Individual benchmark exceptions are captured and
converted into structured failure records.

A failed execution does not terminate the remaining
benchmark suite.

KeyboardInterrupt is not swallowed.

### Progress Reporting

Removed duplicate benchmark progress messages.

The automated runner now displays a single progress
message for each execution attempt.

### Scenario Comparison

Created benchmarks/scenario_comparison.py.

The module groups LLM benchmark results by incident
scenario and calculates model-specific statistics.

Deterministic no-evidence baselines are excluded from
LLM performance comparisons.

### Report Pipeline

Each benchmark session generates four reports:

1. benchmark_results.json
2. benchmark_results.csv
3. model_summary.json
4. scenario_comparison.json

Unique session directories preserve historical reports.

### CLI Integration

Added scenario counts and scenario comparison report
paths to the CLI output.

Existing model selection, case selection, repeat count
and output directory options remain supported.

## 3. Real Benchmark Configuration

Hardware: MacBook Air M2
Runtime: Local Ollama
Models: llama3.2:3b and qwen3:latest
Scenarios: BENCH-001 and BENCH-002
Repetitions: 3 per model per scenario
Total executions: 12
Paid API expenditure: INR 0

Command:

    python -m benchmarks.cli \
      --models llama3.2:3b qwen3:latest \
      --cases BENCH-001 BENCH-002 \
      --repeat 3 \
      --output-dir benchmarks/results

## 4. Overall Results

| Metric | Llama 3.2 | Qwen 3 |
|---|---:|---:|
| Total runs | 6 | 6 |
| Successful runs | 6 | 6 |
| Failed runs | 0 | 0 |
| Average quality | 85.00 | 96.25 |
| Median quality | 86.67 | 96.25 |
| Minimum quality | 73.34 | 92.50 |
| Maximum quality | 90.00 | 100.00 |
| Quality standard deviation | 6.58 | 4.11 |
| Average latency (s) | 3.949 | 69.430 |
| Median latency (s) | 3.697 | 74.704 |
| Minimum latency (s) | 3.030 | 38.324 |
| Maximum latency (s) | 6.279 | 93.159 |
| Latency standard deviation (s) | 1.197 | 23.418 |
| Success rate | 100% | 100% |

## 5. Scenario Comparison

| Scenario | Model | Quality | Latency (s) |
|---|---|---:|---:|
| BENCH-001 | Llama | 90.00 | 4.127 |
| BENCH-001 | Qwen | 100.00 | 58.005 |
| BENCH-002 | Llama | 80.01 | 3.771 |
| BENCH-002 | Qwen | 92.50 | 80.856 |

BENCH-001: Database Connection Failure
BENCH-002: HTTP 500 Errors

## 6. Validation Results

- Successful executions: 12/12
- Valid schemas: 12/12
- Evidence-grounded responses: 12/12
- Quality gates passed: 12/12
- Unsupported evidence items: 0
- Execution errors: 0
- Validation errors: 0

## 7. Engineering Findings

Qwen achieved an average quality score 11.25 points
higher than Llama.

Qwen required approximately 17.58 times Llama's
average response time.

Llama demonstrated faster and more predictable latency.

Qwen demonstrated higher and more consistent quality
scores across the tested scenarios.

## 8. Model Selection Recommendation

Retain Llama 3.2 as the default model for fast incident
triage.

Consider Qwen 3 for deeper secondary investigations.

Intelligent model routing is a proposed future feature
and has not yet been implemented.

## 9. Experimental Limitations

- Only two incident scenarios were evaluated.
- Only three repetitions per model per scenario.
- Testing was performed on one local device.
- Executions were sequential, not randomized.
- Model loading and hardware conditions may affect latency.
- Quality scores are heuristic, not validated accuracy.
- Evidence grounding does not prove root-cause correctness.
- Observed 100% success does not guarantee future reliability.

## 10. Testing and Debugging Journal

New automated tests:

- CSV exporter: 4
- Exception isolation: 5
- Scenario comparison: 7
- Report pipeline: 3
- CLI output: 2

Total new tests verified individually: 21

Previous full-suite baseline: 155 tests
Final verified full-suite count: 176 tests

Full-suite verification completed successfully.

- Total passing tests: 176
- Failed tests: 0
- Test execution time: 0.31 seconds
- Coverage test execution time: 0.66 seconds
- Total measured statements: 1475
- Covered statements: 1472
- Uncovered statements: 3
- Combined reported statement coverage: 99%
- Application statement coverage: 100%
- Whitespace errors: 0
- Benchmark artifacts confirmed as Git-ignored.

Remaining uncovered statements:

- benchmarks/benchmark_analysis.py:212
- benchmarks/benchmark_runner.py:240
- benchmarks/cli.py:99

These are standalone script entry points.

Day 29 development and testing completed successfully.


### Engineering Issues Addressed

1. Limited CSV diagnostics.
   Solution: Expanded the exported schema.

2. Individual exceptions could interrupt benchmark runs.
   Solution: Per-execution exception isolation.

3. Duplicate terminal progress messages.
   Solution: Centralized automated progress reporting.

4. Overall model averages could hide scenario differences.
   Solution: Scenario-level statistical comparisons.

5. CLI did not display scenario comparison metadata.
   Solution: Updated CLI output and mocked report contracts.

No unexpected test failures were observed during the
recorded Day 29 development steps.

## 11. Interview Preparation

Q: How did you compare different AI models?

A: I built an automated benchmark framework that
evaluates multiple LLMs using identical incident
scenarios and repeated executions. It measures
heuristic quality, latency, reliability and consistency.

Q: How did you improve fault tolerance?

A: I isolated individual execution exceptions and
recorded structured failure results so that one failed
benchmark would not terminate the remaining suite.

Q: Why is scenario-level comparison important?

A: Overall averages can hide differences between
incident types. Scenario-level statistics reveal
where each model performs better or worse.

Q: Why did you select Llama as the default?

A: In our limited local experiment, Llama averaged
3.949 seconds per investigation while Qwen averaged
69.430 seconds. Llama is therefore preferable for
fast initial triage, while Qwen is a candidate for
deeper investigations.

Q: Does a quality score of 100 mean perfect accuracy?

A: No. It means the response achieved the maximum
score under our current heuristic evaluation criteria.

## 12. Benchmark Artifact Reference

Local session directory:

benchmarks/results/run_20261124_045500_714520_7db235f6

The generated benchmark artifacts remain local and
are excluded from Git by the existing ignore rules.

