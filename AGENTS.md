# AGENTS.md

## Purpose
Turn a plain-text architecture description into Terraform, run `init/validate/plan`
(with security scanning), and render the plan as a human-readable diagram.

## AWS Account Configuration
All values are non-secret and come from GitHub Repository Variables.

```yaml
AWS_ACCOUNT_ID:     {source: GitHub Repository Variable, required: true,  secret: false}
AWS_ACCOUNT_NAME:   {source: GitHub Repository Variable, required: false, secret: false}
AWS_REGION:         {source: GitHub Repository Variable, default: eu-central-1, secret: false}
AWS_PLAN_ROLE_ARN:  {source: GitHub Repository Variable, required: true,  secret: false}
AWS authentication:
  method: GitHub OIDC
  provider: token.actions.githubusercontent.com
  audience: sts.amazonaws.com
```

Multi-account: `accounts/registry.json` maps a profile (dev/test/prod) to account ID and
role ARN; the workflow selects the profile via input instead of asking for IDs.

## Rules
- Never request or store permanent AWS access keys, root credentials, MFA codes or ~/.aws/credentials.
- Never use AWS root credentials in CI/CD.
- Never run `terraform apply` without explicit approval. The plan role is read-only.
- Without OIDC variables (local/mock mode) use `-var mock=true`; no AWS calls.
- Fix all HIGH/CRITICAL findings from checkov/tfsec before merging.

## Commands
- Generate TF from text: `python scripts/terra_diagram.py generate examples/input.txt terraform/generated.tf`
- Diagram from plan: `python scripts/terra_diagram.py diagram plan.json docs/diagram.md`
- Tests: `python -m unittest discover tests`

## Terraform Style
- Use the official `terraform-aws-modules` (e.g. https://github.com/terraform-aws-modules/terraform-aws-vpc) by default; use raw `resource` blocks only when no suitable module exists.
