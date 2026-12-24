# Architectural Decision Records

Decisions that shape this sample's architecture, recorded as they are made.
Format: Context, Decision, Consequences. Status is one of Proposed, Accepted, Superseded.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-runtime-secret-retrieval.md) | Lambda functions read third-party credentials from Secrets Manager at runtime | Accepted |
| [0002](0002-python-dependency-bundling.md) | Python dependencies are bundled by CDK at synth time, not vendored in the repo | Accepted |
| [0003](0003-rewrite-git-history.md) | Rewrite the public git history to remove deployment artifacts and a non-synthetic record | Accepted |
