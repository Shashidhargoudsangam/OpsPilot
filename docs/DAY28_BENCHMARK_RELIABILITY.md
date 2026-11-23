# OpsPilot — Day 28: Benchmark Reliability and Statistical Analysis

## Objective

Improve the reliability of OpsPilot's AI benchmarking system
through repeated execution, statistical reporting, automated
validation, and report preservation.

## 1. Features Implemented

### Repeated Benchmark Execution

Updated `benchmarks/automated_runner.py`.

- Added `repeats` parameter with default value 1.
- Executes every model/scenario combination multiple times.
- Assigns `repeat_number` to each result.
- Rejects invalid repeat counts.
- Preserves backward compatibility.

Total executions:

    models × scenarios × repeats

Example:

    2 models × 2 scenarios × 3 repeats = 12 executions

### Command-Line Support

Updated `benchmarks/cli.py`.

New argument:

    --repeat N

Example:

    python -m benchmarks.cli \
      --models llama3.2:3b \
      --cases BENCH-001 \
      --repeat 3

Invalid repeat counts are rejected.

### Statistical Analysis

Updated `benchmarks/model_summary.py`.

The summary now includes:

- Total runs
- Successful runs
- Failed runs
- Success rate percentage
- Average quality score
- Median quality score
- Minimum and maximum quality scores
- Sample standard deviation of quality scores
- Average response time
- Median response time
- Minimum and maximum response times
- Sample standard deviation of response times

Failed runs affect the success rate but are excluded from
successful-run quality and response-time statistics.

Sample standard deviation is reported as null when fewer than
two successful measurements are available.

Deterministic no-evidence baselines remain excluded from
model-level LLM statistics.

### Report Preservation

Updated `benchmarks/report_pipeline.py`.

Each benchmark execution saves reports in a unique directory
using a UTC timestamp and random identifier.

Generated files:

- benchmark_results.json
- benchmark_results.csv
- model_summary.json

Previous reports are preserved.

## 2. Real Ollama Benchmark

Model: llama3.2:3b
Scenario: BENCH-001
Repeats: 3

| Run | Heuristic Quality | Response Time |
|-----|-------------------|---------------|
| 1 | 90.0 | 6.228 seconds |
| 2 | 90.0 | 3.000 seconds |
| 3 | 90.0 | 2.856 seconds |

Observed summary:

- Total runs: 3
- Successful runs: 3
- Failed runs: 0
- Success rate: 100%
- Average heuristic quality: 90.0
- Median heuristic quality: 90.0
- Quality sample standard deviation: 0.0
- Average response time: 4.028 seconds
- Median response time: 3.000 seconds
- Minimum response time: 2.856 seconds
- Maximum response time: 6.228 seconds
- Response-time sample standard deviation: 1.907 seconds

All three results were successfully exported and verified.

## 3. Testing

Day 27 baseline: 143 passing tests.

Day 28 added:

- 4 automated-runner tests
- 3 CLI tests
- 4 statistical-analysis tests
- 1 report-preservation test

Expected final total: 155 tests.

The full suite must be rerun before the Day 28 commit.

## 4. Engineering Decisions

### Why repeat benchmarks?

Single-run measurements can be affected by response variability,
model loading, hardware conditions, and other runtime factors.

Repeated runs provide information about consistency.

### Why preserve backward compatibility?

Existing callers can continue using the default repeat count
without modification.

### Why use sample standard deviation?

It measures variation among the observed runs.

A single observation is insufficient to calculate sample
standard deviation.

### Why use timestamped directories?

Repeated benchmark executions should not overwrite previous
experimental evidence.

### Why use mocked tests?

Mocking validates execution logic without requiring expensive
or slow model inference during every automated test run.

## 5. Limitations and Future Improvements

- Heuristic quality is not verified root-cause accuracy.
- Three runs are insufficient for strong statistical conclusions.
- Response times depend on hardware and runtime conditions.
- The current runner is sequential.
- A failed benchmark result must be returned by the underlying
  benchmark layer for the suite to continue; unexpected exceptions
  can still interrupt execution.
- Repeated runs are not automatically grouped by scenario
  in the model-level summary.
- The CSV exporter has not yet been extended to include every
  new statistical field or repeat metadata.
- Progress messages are printed by more than one runner layer.

## 6. Interview Explanation

"During Day 28, I improved OpsPilot's AI benchmarking system by
adding repeated benchmark execution, statistical summaries,
command-line configuration, and unique report directories.

I used automated tests to verify repeat counts, validation,
statistical calculations, and report preservation.

I also executed three real local Ollama benchmarks and measured
both heuristic quality consistency and response-time variation.

The improvements make benchmarking more reproducible and
auditable, while preserving compatibility with the existing
pipeline."
