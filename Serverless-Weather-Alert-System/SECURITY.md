# Security Policy

## Reporting Security Issues

If you discover a security vulnerability in this project, please report it by emailing the AWS Security team at aws-security@amazon.com. Please do not create public GitHub issues for security vulnerabilities.

## Security Scanning

This project uses GitHub CodeQL and Dependabot to continuously scan for security vulnerabilities.

### Recent Security Updates

#### October 2026 - Full security re-scan and remediation

**Scope**: AWS internal Content Security Review scan plus gitleaks, detect-secrets, semgrep, bandit,
pip-audit, npm audit, trivy, checkov, and a manual code review of all first-party code.
**Status**: Remediation in progress on this branch.
**History rewrite (2026-10-30)**: the repository history was rewritten to remove committed deployment artifacts and a non-synthetic example data row. Commit hashes before this date have changed. If you cloned or forked the repository before 2026-10-30, delete your copy and clone again.

**Changes**:
- Removed deployment artifacts that had been committed with environment identifiers (`web-ui/.env`,
  `cdk/outputs.json`, CDK invoke responses). The React build regenerates `.env` from stack outputs.
- Third-party API credentials are now read from Secrets Manager at runtime by each Lambda function.
  Secret values no longer pass through CloudFormation or Lambda environment variables, and API keys
  travel in request headers rather than URLs. See `docs/adr/0001-runtime-secret-retrieval.md`.
- Removed all vendored Python libraries from the Lambda folders. Dependencies are installed by the
  CDK `PythonFunction` bundler from exact-pinned `requirements.txt` files.
  See `docs/adr/0002-python-dependency-bundling.md`.
- Bumped `aws-cdk-lib` to 2.275.0 (fixes CVE-2026-11417 and CVE-2026-13760 in NodejsFunction
  bundling), regenerated the `web-ui` lockfile with `fast-xml-parser` pinned to 5.11.2, and pinned
  all direct dependencies and overrides to exact versions.
- Replaced the fixed temporary admin password in the guides with a generated value.

#### February 2026 - fast-xml-parser DoS Vulnerability Fixed

**Issue**: RangeError DoS Numeric Entities Bug in fast-xml-parser  
**Affected**: `web-ui` dependencies (transitive dependency via AWS Amplify)  
**Status**: Superseded by the October 2026 update, which pins `fast-xml-parser` to 5.11.2.

### Known Scanner Noise

The `web-ui` development toolchain (`react-scripts` 5 and its webpack 5 chain) reports advisories
in build-time-only packages. These do not ship to the browser bundle or to AWS. Production
dependencies of `web-ui` and `cdk` are audited separately with `npm audit --omit=dev`.

## Security Best Practices Implemented

### 1. Secure Communication
- TLS 1.2+ minimum enforced for all external API calls
- Custom SSL context configuration in Lambda functions
- No plaintext HTTP connections

### 2. Secrets Management
- API keys stored in AWS Secrets Manager (not in code)
- Lambda functions receive only the secret name and read the value at runtime with their execution role
- API keys are sent in request headers, never in URLs, and error logs carry only the exception class and HTTP status
- No credentials committed to repository

### 3. Data Protection
- Phone numbers, recipient identifiers, health attributes, and message content are never written to CloudWatch Logs; error paths log the exception class and SQS message id only
- No API keys logged; keys travel in request headers, not URLs
- The dashboard API returns only the fields the UI renders; health attributes stay server-side
- Dashboard messages are deleted from the queue after they are read

### 4. Dependency Management
- All dependencies pinned to exact versions in `requirements.txt`, `package.json`, and lockfiles
- Python dependencies installed at synth time by the CDK bundler, nothing vendored in the repository
- Dependabot enabled for automated security updates
- Regular security audits of npm and pip packages

### 5. AWS Security
- Lambda functions run with least-privilege IAM roles
- DynamoDB encryption at rest enabled
- SQS queues encrypted
- S3 server access logging for the data and web-UI buckets to a dedicated, encrypted log bucket with 90-day expiry
- VPC isolation where applicable

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| Latest  | :white_check_mark: |
| < Latest| :x:                |

We recommend always using the latest version from the `main` branch.

## Security Updates

Security updates are released as soon as possible after a vulnerability is confirmed. Updates are announced via:
- GitHub Security Advisories
- Repository commit messages with `fix:` or `security:` prefix
- Updated SECURITY_FIXES.md (internal documentation, not committed)
