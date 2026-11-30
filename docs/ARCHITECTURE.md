# Architecture

## Execution modes (analysis never requires an AWS login)
| Mode | Workflow | Credentials | What runs |
|---|---|---|---|
| 1 OFFLINE | `offline-validate.yml` | none | generate, fmt, `init -backend=false`, validate, TFLint |
| 2 MOCK | `mock-test.yml` | none | `terraform test` with `mock_provider "aws"` |
| 3 AUTHENTICATED | `plan-oidc.yml` | GitHub OIDC -> STS | init, validate, plan, diagram (no apply) |

An S3 backend or AWS data sources may need AWS at `init`; check them separately.
Untrusted third-party Terraform is never executed with real credentials. `plan-oidc.yml`
runs only on `master`/`develop`, behind protected Environments `aws-dev|test|prod`.

## Branch model
- `master`: protected, releases only. `develop`: integration; PRs target it.
- `feature/offline-mode`, `feature/mock-mode`, `feature/oidc-plan`: one per mode.

## Planned separate repos
- `iac-source-intelligence`: registry/GitHub discovery, licenses, `SOURCE_PROVENANCE.md`.
- `aws-ephemeral-session-broker`: SSO / STS / OIDC / mock session orchestration.
