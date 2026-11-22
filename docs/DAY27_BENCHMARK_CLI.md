# OpsPilot — Day 27
## Benchmark CLI and Real Ollama Reporting

### Objective

Build a command-line interface for running AI benchmarks
without manually editing Python source files.

### Implementation

Created benchmarks/cli.py using Python argparse.

Supported options:

--models
Select one or more AI models.

--cases
Select benchmark scenario IDs.

--output-dir
Choose where generated reports are saved.

The CLI validates scenario IDs before execution.

### Example Command

python -m benchmarks.cli \
  --models llama3.2:3b qwen3:latest \
  --cases BENCH-001 \
  --output-dir benchmarks/results/day27_comparison

### Automated Testing

Created benchmarks/test_cli.py.

Four tests cover:
1. Default CLI arguments
2. Custom models and scenarios
3. Invalid scenario rejection
4. Custom report directory

Full regression results:
- 143 tests passed
- 0 tests failed
- 99% combined statement coverage
- 100% application statement coverage
- 96% CLI statement coverage

### Real Ollama Benchmark

Scenario: BENCH-001
Incident: Database Connection Failure

Model: llama3.2:3b
- Heuristic quality score: 90/100
- Response time: 2.995 seconds
- Successful runs: 1
- Failed runs: 0

Model: qwen3:latest
- Heuristic quality score: 100/100
- Response time: 42.622 seconds
- Successful runs: 1
- Failed runs: 0

Both models completed the scenario successfully.

Qwen achieved a higher heuristic quality score.
Llama completed the investigation approximately 14.2 times faster.

These results are from one run per model and do not establish
general model superiority or diagnostic accuracy.

### Additional Verification

A separate llama3.2:3b live run completed successfully:
- Quality score: 90/100
- Response time: 6.371 seconds
- Schema valid: True
- Execution error: None

JSON, CSV, and model summary reports were generated.

### Observations

1. The CLI successfully executed real local Ollama models.
2. Invalid benchmark IDs were rejected before execution.
3. Benchmark progress messages appeared twice.
4. Response times varied between repeated runs.
5. Benchmark outputs should remain separate from source code.
6. Model quality scores are heuristic evaluation results.

### Debugging and Testing Journal

No functional errors were observed during Day 27.

Coverage observation:
benchmarks/cli.py line 85 was not covered by pytest.
The CLI module entry point was separately exercised
through real terminal execution.

### Future Improvements

- Timestamped output directories
- CLI model validation
- Better error messages for unavailable Ollama models
- Cleaner progress logging
- Repeated benchmark runs for more reliable comparisons
- Additional real-world incident scenarios

### Interview Explanation

"I developed a command-line interface for an AI incident
response benchmarking system using Python argparse.

The CLI accepts AI models, incident scenarios, and output
directories. It validates inputs and integrates with an
automated reporting pipeline.

I wrote four mocked CLI tests and performed real local
Ollama inference using Llama 3.2 and Qwen 3.

The complete project passed 143 tests with 99% combined
statement coverage."
