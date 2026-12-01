# AGENTS.md

## Purpose
Turn a plain-text architecture description into Terraform, run `init/validate/plan`
(with security scanning), and render the plan as a human-readable diagram.
Copilot interprets requirements and authors HCL; the Python engine performs deterministic
validation and reporting. `.github/agents/terraform-architect.agent.md` defines the
Terraform Architect custom agent. JSON models describe proposed architecture, not
Terraform state or a replacement for existing HCL.

## AWS Account Configuration
`accounts/registry.json` maps profiles to account ID, region and plan role. Its IDs
are examples, not verified accounts. Replace and verify them before use; see
`aws-oidc-trust.md`. Authentication is manual, master-only GitHub OIDC.

## Rules
- Never request or store permanent AWS access keys, root credentials, MFA codes or ~/.aws/credentials.
- Never use AWS root credentials in CI/CD.
- Never run `terraform apply` without explicit approval. The plan role is read-only.
- Without OIDC credentials, use `terraform test` with `mock_provider` and the
  source inventory for diagrams. `-var mock=true` alone does not prevent AWS calls.
- Fix all HIGH/CRITICAL findings from checkov/tfsec before merging.

## Commands
- Read `request.txt` and use the Terraform Architect custom agent interactively; CI
  validates committed HCL and does not invoke Copilot or generate HCL.
- Validate model: `python scripts/factory.py validate examples/architecture.json`
- Report plan action counts without values: `terraform show -json tfplan | python scripts/factory.py plan-report -`
- Compare public repos: `python scripts/factory.py compare-repos https://github.com/OWNER/REPO https://github.com/OWNER/OTHER`
- Tests: `python -m unittest discover tests`

## Terraform Style
- Use the official `terraform-aws-modules` (e.g. https://github.com/terraform-aws-modules/terraform-aws-vpc) by default; use raw `resource` blocks only when no suitable module exists.
