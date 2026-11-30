# terra-diagram

Turn a plain-text architecture request into Terraform, validate and scan it, and render the result as diagrams
that are visible directly on GitHub (no artifact zip to download).

## Architecture

<!-- BEGIN_DIAGRAM -->
```mermaid
graph LR
  n0["aws_iam_role<br/>node [+]"]
  n1["aws_iam_role_policy_attachment<br/>ssm [+]"]
  n2["aws_iam_instance_profile<br/>node [+]"]
  n3["aws_instance<br/>frontend [+]"]
  n4["aws_instance<br/>backend [+]"]
  n5["aws_lb<br/>frontend [+]"]
  n6["aws_lb_target_group<br/>frontend [+]"]
  n7["aws_lb_target_group_attachment<br/>frontend [+]"]
  n8["aws_lb_listener<br/>frontend [+]"]
  n9["aws_vpc<br/>this [+]"]
  n10["aws_default_security_group<br/>this [+]"]
  n11["aws_subnet<br/>private [+]"]
  n12["aws_route_table<br/>private [+]"]
  n13["aws_route_table_association<br/>private [+]"]
  n14["aws_cloudwatch_log_group<br/>flow [+]"]
  n15["aws_iam_role<br/>flow [+]"]
  n16["aws_iam_role_policy<br/>flow [+]"]
  n17["aws_flow_log<br/>this [+]"]
  n18["aws_security_group<br/>frontend [+]"]
  n19["aws_security_group<br/>backend [+]"]
  n20["aws_vpc_security_group_ingress_rule<br/>frontend_https [+]"]
  n21["aws_vpc_security_group_egress_rule<br/>frontend_vpc [+]"]
  n22["aws_vpc_security_group_egress_rule<br/>backend_vpc [+]"]
  n23["aws_vpc_security_group_ingress_rule<br/>backend_from_frontend [+]"]
  n24["aws_vpc_security_group_ingress_rule<br/>backend_cluster [+]"]
  n1 --> n0
  n2 --> n0
  n3 --> n2
  n3 --> n18
  n3 --> n11
  n4 --> n2
  n4 --> n19
  n4 --> n11
  n5 --> n11
  n6 --> n9
  n7 --> n3
  n7 --> n6
  n8 --> n5
  n8 --> n6
  n10 --> n9
  n11 --> n9
  n12 --> n9
  n13 --> n12
  n13 --> n11
  n16 --> n14
  n16 --> n15
  n17 --> n14
  n17 --> n15
  n17 --> n9
  n18 --> n9
  n19 --> n9
  n20 --> n18
  n21 --> n18
  n22 --> n19
  n23 --> n19
  n23 --> n18
  n24 --> n19
```

[Open the editable draw.io version](docs/architecture.drawio)
<!-- END_DIAGRAM -->

The draw.io file uses the official AWS (aws4) icon library with Cloud > Account > Region > VPC groups.

## Terraform module docs

<!-- BEGIN_TF_DOCS -->
<!-- END_TF_DOCS -->

## Flow

```mermaid
flowchart LR
    A[request.txt / input.txt] --> B[terra_diagram.py generate]
    B --> C[terraform/*.tf]
    C --> H[pre-commit: terraform-docs + update_readme.py]
    H --> R[README: mermaid + module docs + docs/architecture.drawio]
    C --> D[offline-validate / mock-test / security]
    D --> E[plan-oidc via GitHub OIDC, no apply]
    R --> P[docs workflow: fails the PR if README is stale]
```

## Usage

```bash
pip install pre-commit && pre-commit install          # docs refresh on every commit
python scripts/update_readme.py                       # refresh diagrams manually
python scripts/drawio_diagram.py plan.json out.drawio --account dev --region eu-central-1
python -m unittest discover tests
```

See [AGENTS.md](AGENTS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Text description → Terraform → `validate` + security scan → `plan` → Mermaid diagram.

1. Write `input.txt` (see `examples/input.txt`).
2. CI (`.github/workflows/plan.yml`) generates `terraform/generated.tf`, validates, scans with checkov, plans and publishes `docs/diagram.md`.
3. Auth is GitHub OIDC only (see `aws-oidc-trust.md`); no static AWS keys. Multi-account via `accounts/registry.json`.
4. Without a configured role, the plan runs in mock mode (`-var mock=true`, no AWS calls).

Local: `python3 scripts/terra_diagram.py generate examples/input.txt terraform/generated.tf` and `python3 -m unittest discover tests`.
