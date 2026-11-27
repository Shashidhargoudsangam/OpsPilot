# OpsPilot AWS Cost Strategy

## 1. Objective

Integrate OpsPilot with AWS while targeting zero
additional personal expenditure.

No paid services will be provisioned without
explicit approval.

## 2. Zero-Expenditure Constraint

- Target personal expenditure: INR 0.
- Prefer the AWS Free plan if eligible.
- Verify account eligibility before provisioning.
- Do not upgrade to a paid AWS plan.
- Do not use paid AI APIs.
- Use local alternatives when necessary.

## 3. Proposed Cloud Architecture

Local components:

- Python application.
- Ollama AI inference.
- Llama 3.2 and Qwen 3 models.
- Streamlit dashboard.
- Boto3 SDK.

Proposed AWS components:

- AWS IAM.
- CloudWatch Logs.
- Amazon S3.

No EC2 or cloud GPU instances are required
for the initial hybrid architecture.

## 4. Monthly Workload Estimation

| Metric | Estimated usage |
| --- | --- |
| CloudWatch log groups | 1 |
| Daily log events | 100 |
| Monthly log events | 3000 |
| Average log event size | 1 KB |
| Monthly raw log ingestion | 3 MB |
| Log retention | 7 days |
| Retained raw logs | 0.70 MB |
| S3 buckets | 1 |
| Monthly reports | 100 |
| Average report size | 10 KB |
| New monthly report storage | 1 MB |
| Daily investigations | 10 |
| Monthly investigations | 300 |
| EC2 instances | 0 |
| Paid AI API requests | 0 |

These are illustrative workload estimates,
not guaranteed billing measurements.

## 5. CloudWatch Cost Safeguards

- Use one dedicated development log group.
- Use small synthetic log datasets.
- Configure seven-day log retention.
- Default log lookback to 60 minutes.
- Default maximum retrieved events to 100.
- Bound pagination and retry attempts.
- Avoid unnecessary repeated log queries.
- Monitor actual ingestion and retrieval usage.

## 6. Amazon S3 Cost Safeguards

- Use one dedicated report bucket.
- Store compact JSON investigation reports.
- Avoid unnecessary object uploads.
- Prevent accidental duplicate writes.
- Monitor cumulative report storage.
- Review object cleanup requirements.
- Avoid unnecessary data transfers.

## 7. AI Inference Cost Safeguards

- Run AI models locally using Ollama.
- Use intelligent model routing.
- Skip AI inference when evidence is absent.
- Avoid paid external AI APIs.
- Avoid cloud GPU infrastructure.

## 8. AWS Account Eligibility Verification

Before provisioning any AWS resources, verify:

- Account creation date and eligibility.
- Current AWS account plan.
- Available promotional credits.
- Credit expiration date.
- Required service availability.
- Sydney-region pricing (ap-southeast-2).
- Applicable service restrictions.
- Billing and payment requirements.

Account eligibility is currently unverified.

## 9. Billing Monitoring Strategy

- Review available credits before provisioning.
- Configure suitable budget notifications.
- Review actual usage during development.
- Monitor credit expiration.
- Stop cloud experiments if costs become uncertain.

Budget notifications are not guaranteed hard
spending limits and may be delayed.

## 10. Prohibited Infrastructure

The initial project does not require:

- EC2 instances.
- Cloud GPU instances.
- NAT gateways.
- Managed Kubernetes clusters.
- Paid database instances.
- Paid external AI APIs.
- Unnecessary managed infrastructure.

## 11. Local Alternative Strategy

If live AWS integration cannot be performed
without personal expenditure:

- Use mocked AWS services with Moto.
- Use local S3-compatible storage where appropriate.
- Preserve the existing local investigation workflow.
- Test cloud adapters without live AWS requests.

Mocked integration must not be represented
as a verified live AWS deployment.

## 12. Resource Cleanup Strategy

After cloud experiments:

- Review remaining AWS resources.
- Remove unnecessary test resources.
- Review stored logs and reports.
- Verify remaining usage and billing.
- Preserve important reports locally.

Cleanup operations must be performed using
an authorized administrative identity.

## 13. Predeployment Cost Checklist

- [ ] Verify AWS account eligibility.
- [ ] Verify account plan and available credits.
- [ ] Verify current regional pricing.
- [ ] Verify required service availability.
- [ ] Configure billing notifications.
- [ ] Confirm zero-expenditure strategy.
- [ ] Review planned resource quantities.
- [ ] Review resource cleanup procedures.

## 14. Current Verification Results

- Local workload calculations: 5 assertions passed.
- Monthly raw log ingestion estimate: 3 MB.
- Retained raw log estimate: 0.70 MB.
- New monthly report storage estimate: 1 MB.
- AWS resources provisioned by the project: zero.
- Live AWS pricing verification: pending.
- AWS account eligibility verification: pending.

## 15. Current Limitations

Workload estimates do not include every possible
AWS request, metadata overhead, retry, storage
charge, tax, or data transfer charge.

Application configuration limits are not yet
enforced by live cloud adapters.

Zero expenditure cannot be guaranteed until
account eligibility and service terms are verified.

## 16. Cost Strategy Status

Local cost planning is complete.

Live AWS eligibility and pricing verification
must be completed before resource provisioning.
