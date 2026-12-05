# Security

## Implemented Controls

- Structured incident validation.
- Restricted report identifiers.
- Credential pattern redaction.
- Bounded evidence and prompt sizes.
- Separation of instructions and untrusted evidence.
- Structured AI output validation.
- Private runtime directory and file permissions.
- Symbolic link checks.
- Bounded local report reads.
- Conditional S3 uploads with encryption.
- Bounded cloud pagination.
- Localhost-only dashboard binding.
- CORS and XSRF protection.
- Dependency vulnerability auditing.

## Sensitive Data

Never commit credentials, environment files, runtime logs,
private incident reports or generated benchmark results.

## Remaining Risks

- Redaction is not comprehensive.
- Production authentication is absent.
- Live IAM permissions remain unverified.
- Filesystem controls do not provide complete protection
  against hostile concurrent filesystem modifications.
- Legacy logging is not fully bounded.
- AI recommendations require human review.
- Dependency audit findings are point-in-time.
- No comprehensive penetration test has been performed.

## Reporting Issues

Report security issues privately to the repository owner.
Do not publish credentials or sensitive incident data in issues.

See DAY39_SECURITY_HARDENING.md for the detailed risk register.
