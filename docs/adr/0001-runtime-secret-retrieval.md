# ADR 0001: Lambda functions read third-party credentials from Secrets Manager at runtime

Date: 2026-10-30
Status: Accepted

## Context

The compute stack originally resolved the Tomorrow.io API key at deploy time with
`secretValue.unsafeUnwrap()` and placed it in the WeatherFetch function's environment
variables. The function then put the key in the request URL query string and logged raw
exception text on failure. The Africa's Talking SMS credentials were deployed as literal
`NOT_CONFIGURED` environment variables with the Secrets Manager path commented out.

A security re-scan on 2026-10-28 (Holmes CSR rubric, checkov CKV_AWS_173, manual review)
flagged this as a credential-handling anti-pattern: anyone with
`lambda:GetFunctionConfiguration` could read the key, failed requests could write it to
CloudWatch Logs, and the sample teaches the pattern to every reader who copies it.

## Decision

Functions receive only the secret name through their environment. Each function calls
`secretsmanager:GetSecretValue` with its execution role on first use and caches the value
for the life of the container. API keys travel in request headers, never in URLs. Error
paths log the exception class and HTTP status only.

The Africa's Talking secret is wired the same way, with `grantRead` in place, so enabling
SMS requires only creating the secret and uncommenting the SQS event source.

## Consequences

- The secret value never appears in the CloudFormation template, function configuration,
  or logs. The existing `grantRead` is now the only access path, which is least privilege.
- One extra Secrets Manager call per cold start. Negligible at this sample's scale.
- Secret rotation takes effect on the next cold start without a redeploy.
- `fromSecretNameV2` grants against a `-??????` suffixed ARN, which cdk-nag reports as a
  wildcard; this is suppressed with an explanatory reason in the compute stack.
