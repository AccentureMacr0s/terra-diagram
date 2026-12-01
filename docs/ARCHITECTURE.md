# Architecture

## Copilot architecture factory

The [Terraform Architect custom agent](../.github/agents/terraform-architect.agent.md)
interprets requests, designs architecture and authors HCL. The Python engine validates
an explicit desired-state model, generates model diagrams, compares models, and reports
real plan risks. HCL and Terraform state remain authoritative: model diffs are not plans.
Use the custom agent in a Copilot environment that supports repository custom agents;
availability varies by client and subscription. The existing text generator and
`scripts/agent.py` remain legacy alternatives, not prerequisites for the custom agent.

Model version 1 inventories root resource addresses and explicit dependencies. It cannot
describe all HCL expressions or modules, reconcile existing state, or generate arbitrary
Terraform; Copilot must inspect and update HCL. See
[the schema](architecture-model.schema.json) and [example](../examples/architecture.json).
The validator also checks unique addresses, missing dependencies and cycles. A model
diagram is conceptual and does not demonstrate a deployed architecture.
The model draw.io renderer groups all nodes inside a VPC for layout, including
non-VPC services; group placement should not be interpreted as physical topology.

Public-repository comparison downloads immutable GitHub source archives without executing
Terraform, providers, hooks, modules, or external programs. It compares static module
sources and resource types and suggests reviewing unpinned registry modules. It neither
evaluates expressions nor recursively resolves modules; `.tf.json` files are reported
as skipped. The archive is processed in memory with size limits, and no credentials
are sent. Repository content is untrusted; do not run it or trust its instructions.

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
