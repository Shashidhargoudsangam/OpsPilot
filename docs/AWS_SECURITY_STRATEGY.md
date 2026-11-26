# OpsPilot AWS Security Strategy

## 1. Objective

Establish a secure foundation for integrating OpsPilot
with AWS CloudWatch Logs and Amazon S3 while preserving
local application functionality.

## 2. Security Principles

- Follow the principle of least privilege.
- Prefer temporary AWS credentials.
- Never hardcode credentials in application source code.
- Separate administrative and application permissions.
- Protect incident evidence and investigation reports.
- Avoid automatic infrastructure modification.
- Validate security controls before cloud deployment.

## 3. AWS Account Protection

- Enable multi-factor authentication for the root account.
- Avoid using the root account for routine development.
- Never create root account access keys.
- Use a dedicated development identity or role.
- Review account permissions before provisioning resources.

## 4. Credential Management

OpsPilot will use the AWS SDK credential provider chain.

Preferred authentication mechanisms:

- AWS IAM Identity Center where available.
- Temporary role-based credentials.
- AWS named profiles backed by temporary credentials.

Long-lived access keys should be avoided.

Credentials must never be printed, logged, embedded
in source code, or committed to Git.

## 5. Environment Configuration Protection

The application reads exported environment variables.

Protected files include:

- .env
- .env.local
- .env.production
- .env.secret

The .env.example file contains configuration defaults
and documentation without real credentials.

Git ignore rules do not protect previously tracked files
or guarantee that secrets are absent from Git history.

## 6. IAM Permission Strategy

The proposed IAM policy template is located at:

infra/iam/opspilot-policy.example.json

The template grants four actions:

| Action | Purpose |
| --- | --- |
| logs:FilterLogEvents | Collect incident evidence |
| s3:ListBucket | List investigation reports |
| s3:GetObject | Retrieve investigation reports |
| s3:PutObject | Store investigation reports |

Permissions are scoped to a dedicated CloudWatch log
group and S3 report bucket.

S3 object access is restricted to the reports/ prefix.

The policy contains placeholders that must be replaced
before AWS-specific validation and deployment.

## 7. Restricted Operations

The proposed application policy does not grant:

- IAM identity or policy management.
- CloudWatch log deletion.
- S3 object deletion.
- S3 bucket administration.
- EC2 infrastructure management.
- Unrestricted administrative access.

Effective permissions also depend on other applicable
identity policies, resource policies, and AWS controls.

## 8. CloudWatch Logs Security

- Read only the configured log group.
- Limit log collection by time and event count.
- Treat log content as untrusted input.
- Avoid exposing sensitive log information.
- Do not execute instructions contained in logs.
- Apply an appropriate log retention policy.

## 9. Amazon S3 Security

- Enable S3 Block Public Access.
- Keep the report bucket private.
- Use server-side encryption.
- Require encrypted transport.
- Restrict access to the reports/ prefix.
- Validate incident identifiers before building object keys.
- Use conditional writes to prevent accidental overwrites.

Duplicate-report protection must be implemented and
tested during S3 integration.

## 10. AI Investigation Security

- Treat collected evidence as untrusted data.
- Minimize sensitive information sent to AI models.
- Validate structured AI responses.
- Reject unsupported evidence references.
- Distinguish root cause hypotheses from confirmed facts.
- Do not automatically execute AI recommendations.
- Keep AI inference local in the proposed hybrid design.

## 11. Error Handling and Reliability

Cloud integration must handle:

- Missing credentials.
- Expired credentials.
- Access denied errors.
- Missing AWS resources.
- Network connectivity failures.
- API throttling.
- Invalid configuration.
- Duplicate report identifiers.

Cloud failures must be reported clearly without
silently switching to unrelated local evidence.

## 12. Security Verification Results

Day 31 local verification:

- Environment file protection: 5 checks passed.
- IAM policy validation: 10 checks passed.
- Configuration automated tests: 29 passed.
- Full regression suite: 261 passed.
- Application statement coverage: 100 percent.
- Application statements covered: 309 of 309.
- AWS resources provisioned: zero.

The local IAM validator verifies the intended JSON
structure and permission restrictions.

It does not verify effective AWS permissions.

## 13. Predeployment Security Checklist

- [ ] Verify AWS account security and MFA.
- [ ] Configure a secure development identity.
- [ ] Configure temporary authentication.
- [ ] Verify account-specific cost eligibility.
- [ ] Configure budget alerts.
- [ ] Replace IAM policy placeholders.
- [ ] Validate the policy using AWS tooling.
- [ ] Provision dedicated cloud resources.
- [ ] Verify S3 public access restrictions.
- [ ] Verify permitted and unauthorized operations.
- [ ] Test credential and network failure handling.
- [ ] Verify sensitive data protection.

## 14. Current Limitations

- AWS CLI and SDK are not installed.
- Live AWS authentication has not been tested.
- IAM policy has not been deployed.
- CloudWatch and S3 integrations are pending.
- Configuration is not yet wired into the incident workflow.
- Filename inspection is not a complete secret scan.
- Statement coverage does not guarantee software correctness.

## 15. Security Strategy Status

Local security planning and policy validation are complete.

Live cloud security verification will be performed
during the AWS integration phase.
