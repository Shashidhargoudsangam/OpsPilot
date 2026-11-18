
# OpsPilot — Day 24: AI Investigation Quality Evaluation

## 1. Objective

Build a measurable quality evaluation system for
AI-generated incident investigations.

The evaluator estimates investigation quality using
evidence utilization, recommendation actionability,
uncertainty completeness, and hypothesis relevance.

## 2. Files Created

- benchmarks/quality_evaluator.py
- benchmarks/test_quality_evaluator.py

## 3. Quality Metrics

### Evidence Utilization — 30%

Measures how much supplied evidence is cited by the AI.

Formula:
Evidence Utilization =
(Unique Valid Evidence Cited / Unique Supplied Evidence) * 100

### Recommendation Actionability — 30%

Estimates how many recommendations contain recognized
action verbs such as check, verify, inspect, or review.

### Uncertainty Completeness — 20%

Estimates whether the AI acknowledges uncertainty
and provides an explanation.

### Hypothesis Relevance — 20%

Measures expected keyword coverage in the
root-cause hypothesis.

This reuses the existing benchmark keyword coverage
function.

## 4. Overall Quality Score

Formula:

Overall Score =
(Evidence Utilization * 0.30)
+ (Recommendation Actionability * 0.30)
+ (Uncertainty Completeness * 0.20)
+ (Hypothesis Relevance * 0.20)

The weights are initial engineering choices,
not scientifically validated measurements.

## 5. Evidence Safety Gate

If the investigation cites evidence that was not
supplied, the quality gate fails.

In that case:
- quality_gate_passed = False
- overall_quality_score = 0.0

The gate currently checks unsupported evidence only.

## 6. Manual Integration Test

Test scenario:
Database connection timeout.

Results:

- Evidence utilization: 66.67%
- Recommendation actionability: 100%
- Uncertainty completeness: 100%
- Hypothesis relevance: 100%
- Unsupported evidence: None
- Quality gate: Passed
- Overall quality score: 90.0/100

## 7. Automated Testing

Quality evaluator:
31 tests passed.

Full regression:
122 tests passed in 0.62 seconds.

Coverage:
- Production application: 100%
- Quality evaluator: 100%
- Combined measured files: 99%

Uncovered statements:
- benchmarks/benchmark_analysis.py:212
- benchmarks/benchmark_runner.py:240

## 8. Testing and Debugging Journal

### Tests Performed

1. Full, partial, and zero evidence utilization
2. Duplicate evidence handling
3. Unsupported evidence detection
4. Recommendation actionability
5. Empty and case-insensitive inputs
6. Uncertainty completeness
7. Hypothesis keyword relevance
8. Weighted quality calculation
9. Fabricated evidence rejection
10. Full regression and coverage

### Bugs Encountered

No failing tests were observed during Day 24.

### Known Limitations

1. Keyword coverage does not prove diagnostic accuracy.
2. Action verbs do not guarantee useful recommendations.
3. Substring matching can produce false positives.
4. The quality gate does not reject every weak investigation.
5. The evaluator has not been validated against
   human-reviewed incident investigations.
6. Statement coverage does not guarantee correctness.

## 9. Interview Explanation

Question:
How did you evaluate the quality of AI investigations?

Answer:
I implemented a Python-based heuristic evaluation
module that measures evidence utilization,
recommendation actionability, uncertainty completeness,
and hypothesis keyword relevance.

I combined these metrics using weighted scoring
and added a safety gate that rejects investigations
citing unsupported evidence.

I wrote 31 automated tests for the evaluator
and verified that the complete 122-test regression
suite passed.

I also documented limitations because heuristic
scores cannot independently establish diagnostic
accuracy or production readiness.

## 10. Day 24 Outcome

The quality evaluation module and its automated
tests were completed successfully.

Next improvements:
- Evaluate actual AI responses across multiple incidents.
- Compare quality metrics against human-reviewed labels.
- Strengthen quality-gate criteria.
- Improve keyword matching.
