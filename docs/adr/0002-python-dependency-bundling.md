# ADR 0002: Python dependencies are bundled by CDK at synth time, not vendored in the repo

Date: 2026-10-30
Status: Accepted

## Context

Two Lambda folders (`weather-fetch`, `send-sms`) carried about 3 MB of copied library
source (`requests`, `urllib3`, `certifi`, `idna`, `charset_normalizer`) produced by a
`bundle.sh` script running `pip install -t .`. The 2026-10-28 re-scan found the copies
were already behind on security fixes (urllib3 2.6.3, requests 2.32.5, idna 3.11), and 16
of the 56 Holmes findings plus every bandit and semgrep hit pointed at upstream code the
project does not own. The `requirements.txt` files used open `>=` ranges.

## Decision

Use the `PythonFunction` construct from `@aws-cdk/aws-lambda-python-alpha` for the two
functions with third-party dependencies. CDK installs the pinned `requirements.txt` inside
the official Lambda build container at synth time. All vendored library directories,
`.dist-info` folders, and `bundle.sh` are deleted. Every `requirements.txt` pins exact
versions, including transitive packages, so builds are reproducible.

Functions with no third-party dependencies stay on plain `lambda.Function` with
`Code.fromAsset`, which needs no container.

Committed TypeScript compile output (`cdk/**/*.js`, `*.d.ts`) is removed and ignored;
`cdk.json` already runs the app through `ts-node`, so the compiled twins were unused and
double-counted by scanners.

## Consequences

- `cdk synth` and `cdk deploy` now require a container runtime: Docker, or Finch with
  `CDK_DOCKER=finch`. Documented in the deployment guide prerequisites.
- Dependency upgrades become a one-line pin change plus redeploy.
- Scanner output now reflects first-party code only.
- `aws-lambda-python-alpha` is an experimental module; its API may change between minor
  CDK releases. The version is pinned to match `aws-cdk-lib` exactly.
