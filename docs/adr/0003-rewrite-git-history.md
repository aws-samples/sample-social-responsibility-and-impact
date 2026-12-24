# ADR 0003: Rewrite the public git history to remove deployment artifacts and a non-synthetic record

Date: 2026-10-30
Status: Accepted

## Context

The 2026-10-28 security re-scan found that the initial public commit (2026-01-26) and later
commits contained files that should never have been published: `web-ui/.env` and
`cdk/outputs.json` with live environment identifiers (account ID, Cognito pool and client IDs,
API Gateway and CloudFront hostnames), CDK invoke responses, and a committed `cdk/cdk.out/`
directory. Separately, the CSV example row in `scripts/README.md` was confirmed by the author to
be a real record from the operating program's dataset: a stable identifier together with
pregnancy status, a medical condition, a delivery date, and a named facility.

All of these were removed from the working tree on 2026-10-30. Removal from the tip does not
remove them from history; anyone can retrieve earlier versions of the files from the public
repository.

The environment identifiers alone would not justify a rewrite. The stack they belong to has been
torn down and the hostnames no longer resolve. The health record is different: a pseudonymous
identifier tied to health attributes is personal data under Kenya's Data Protection Act and
comparable regimes, and it is in a public repository.

## Decision

Rewrite the history of `main` with `git filter-repo` to remove `web-ui/.env`, `cdk/outputs.json`,
`cdk/response*.json`, and `cdk/cdk.out/` from every commit, and to replace the non-synthetic row
and its identifiers in `scripts/README.md` with the synthetic values now in the file. Force-push
the rewritten `main`, rebase the remediation branch onto it, and open the remediation as a normal
pull request against the clean history.

Follow with the two steps a force-push cannot perform: a request to GitHub Support to purge
cached views and unreachable commits, and a check of existing forks, whose owners keep the old
history until they re-clone.

## Consequences

- All prior commit hashes change. Anyone holding a clone or fork must re-clone. The README and
  SECURITY.md say so.
- The rewrite is performed first on a throwaway clone and verified with gitleaks across the full
  history and a grep of every commit for the removed identifiers before it touches the real
  repository.
- Force-pushing `main` requires an administrator of the repository to permit it, which may mean
  temporarily lifting branch protection.
- Until GitHub Support completes the purge, the old commits remain reachable by anyone who
  recorded a SHA. This is documented rather than hidden.
- Future prevention: the ignore rules now cover every removed path, the sample ships only
  synthetic data, and `RESPONSIBLE_AI.md` states that real recipient records must never be
  committed.
