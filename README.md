# terra-diagram

Text description → Terraform → `validate` + security scan → `plan` → Mermaid diagram.

1. Write `input.txt` (see `examples/input.txt`).
2. CI (`.github/workflows/plan.yml`) generates `terraform/generated.tf`, validates, scans with checkov, plans and publishes `docs/diagram.md`.
3. Auth is GitHub OIDC only (see `aws-oidc-trust.md`); no static AWS keys. Multi-account via `accounts/registry.json`.
4. Without a configured role, the plan runs in mock mode (`-var mock=true`, no AWS calls).

Local: `python3 scripts/terra_diagram.py generate examples/input.txt terraform/generated.tf` and `python3 -m unittest discover tests`.
