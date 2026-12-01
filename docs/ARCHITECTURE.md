# Architecture

## Copilot architecture factory

The [Terraform Architect custom agent](../.github/agents/terraform-architect.agent.md)
interprets requests, designs architecture and authors HCL. The Python engine validates
an explicit desired-state model, generates model diagrams, compares models, and reports
real plan risks. HCL and Terraform state remain authoritative: model diffs are not plans.
Use the custom agent in a Copilot environment that supports repository custom agents;
availability varies by client and subscription. The existing text generator and
`scripts/agent.py` remain legacy alternatives, not prerequisites for the custom agent.

Model version 1 accepts managed resource instance addresses in root or nested modules,
including numeric and quoted instance keys. Properties can contain nested strings,
numbers, booleans, lists and objects; `{"$ref": "ADDRESS"}` denotes a model resource
reference. References and dependencies must resolve to model resources and be acyclic.
The model does not evaluate HCL expressions, validate AWS semantics, reconcile deployed
state, or generate arbitrary Terraform; Copilot must inspect and update HCL. See
[the schema](architecture-model.schema.json) and [example](../examples/architecture.json).
The validator also checks unique addresses, missing dependencies and cycles. A model
diagram is conceptual and does not demonstrate a deployed architecture.
The generic draw.io renderer uses Cloud/Account/Region layout, not inferred VPC
containment. Its edges are configuration references, not verified connections.
`scripts/overview_diagram.py` is a Windows RDS-specific example: fixed positions,
ports, AD/DNS, SQL and some conceptual relationships are not derived from HCL.

### Interactive authoring and CI workflow

Use `request.txt` as the single canonical architecture request. In a Copilot client
that supports repository custom agents, follow this sequence:

1. Read `request.txt`, existing Terraform, repository instructions and relevant models.
2. Ask the Terraform Architect to produce/update a proposed architecture model when
   useful, then validate it with `python scripts/factory.py validate MODEL`.
3. Have the Architect author the required Terraform HCL. A JSON model is a proposal
   and diagram input; model validation or generation does not generate complete,
   production-ready Terraform.
4. Validate the committed HCL with Terraform formatting, initialization without a
   backend, validation, mock-provider tests and the configured static checks.
5. Render diagrams from the model or validated source inventory, labeling each as an
   approximation. Only a sanitized aggregate may be produced from a real plan.

GitHub Actions validate the HCL checked into the branch; they do not invoke the
interactive Copilot Architect or generate infrastructure from a request. The old
`scripts/agent.py` LLM path is a manually invoked legacy utility and is not used by CI;
there is no `input.txt` generation path in the documented workflow.

Public-repository comparison downloads immutable GitHub source archives without executing
Terraform, providers, hooks, modules, or external programs. It compares static module
sources and resource types and suggests reviewing unpinned registry modules. It neither
evaluates expressions nor recursively resolves modules; `.tf.json` files are reported
as skipped. The archive is processed in memory with size limits, and no credentials
are sent. Repository content is untrusted; do not run it or trust its instructions.

## Execution modes (analysis never requires an AWS login)
| Mode | Workflow | Credentials | What runs |
|---|---|---|---|
| 1 OFFLINE | `offline-validate.yml`, `plan.yml` | none | committed HCL fmt, `init -backend=false`, validate, TFLint; approximate source inventory |
| 2 MOCK | `mock-test.yml` | none | `terraform test` with `mock_provider "aws"` and a sanitized diagram of the mock test plan |
| 3 AUTHENTICATED | `plan-oidc.yml` | GitHub OIDC -> STS | init, validate, plan, sanitized aggregate report (no apply) |

An S3 backend or AWS data sources may need AWS at `init`; check them separately.
Untrusted third-party Terraform is never executed with real credentials. `plan-oidc.yml`
runs only via manual dispatch on `master`; see the OIDC trust documentation for the
environment-subject tradeoff and production approval limitation. The source inventory
parses root `.tf` HCL syntax trees and extracts direct traversals, but does not evaluate
locals, modules, expressions, instance counts, state, or actual changes. It rejects
`.tf.json` and lists unresolved module calls. `count` and `for_each` are labelled
unresolved; synthetic `create` actions are an internal diagram format, not a plan.
For actual resource instances and configuration references use Terraform plan JSON.
Neither plan references nor state alone prove network topology; Terraform state-only
graph rendering and complete dynamic/module dependency resolution are not implemented.
Mermaid includes plan resource changes; the generic draw.io/PNG graph omits resource
types without a registered icon and their edges. Plan diagrams may contain sensitive
addresses or instance keys and must not be published without review.
The mock workflow pipes Terraform test JSON directly to a diagram renderer and uploads
only the value-free diagram. It groups instances by source resource and uses approximate
source references for edges; it is not a plan against AWS state. The renderer currently
requires the root resource inventory and fails on module or data-source changes.

## Branch model
- `master`: releases only; configure branch protection before AWS use. `develop`: integration.
- `feature/offline-mode`, `feature/mock-mode`, `feature/oidc-plan`: one per mode.

## Planned separate repos
- `iac-source-intelligence`: registry/GitHub discovery, licenses, `SOURCE_PROVENANCE.md`.
- `aws-ephemeral-session-broker`: SSO / STS / OIDC / mock session orchestration.
