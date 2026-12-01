# terra-diagram

![Conceptual AWS architecture overview](docs/overview.png)

Turn a plain-text architecture request into Terraform, validate and scan it, and render the result as diagrams
that are visible directly on GitHub (no artifact zip to download).

The [editable overview](docs/overview.drawio) is based on an **offline approximation** of the
Terraform source, not a saved plan or deployed infrastructure. Remote access, DNS, and the
session broker are conceptual only; the internal load balancer has no provisioned remote
connectivity. Account profiles are examples. Solid lines show configured relationships;
dashed lines show illustrative relationships. The overview's Chef-specific port labels
are curated from the example configuration, not extracted from a plan; update them if
the configuration changes.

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
## Requirements

| Name | Version |
|------|---------|
| <a name="requirement_terraform"></a> [terraform](#requirement\_terraform) | >= 1.5.0 |
| <a name="requirement_aws"></a> [aws](#requirement\_aws) | ~> 5.0 |

## Providers

| Name | Version |
|------|---------|
| <a name="provider_aws"></a> [aws](#provider\_aws) | 5.100.0 |

## Modules

No modules.

## Resources

| Name | Type |
|------|------|
| [aws_cloudwatch_log_group.flow](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/cloudwatch_log_group) | resource |
| [aws_default_security_group.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/default_security_group) | resource |
| [aws_flow_log.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/flow_log) | resource |
| [aws_iam_instance_profile.node](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_instance_profile) | resource |
| [aws_iam_role.flow](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role) | resource |
| [aws_iam_role.node](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role) | resource |
| [aws_iam_role_policy.flow](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role_policy) | resource |
| [aws_iam_role_policy_attachment.ssm](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role_policy_attachment) | resource |
| [aws_instance.backend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/instance) | resource |
| [aws_instance.frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/instance) | resource |
| [aws_lb.frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb) | resource |
| [aws_lb_listener.frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb_listener) | resource |
| [aws_lb_target_group.frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb_target_group) | resource |
| [aws_lb_target_group_attachment.frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb_target_group_attachment) | resource |
| [aws_route_table.private](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route_table) | resource |
| [aws_route_table_association.private](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route_table_association) | resource |
| [aws_security_group.backend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/security_group) | resource |
| [aws_security_group.frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/security_group) | resource |
| [aws_subnet.private](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/subnet) | resource |
| [aws_vpc.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc) | resource |
| [aws_vpc_security_group_egress_rule.backend_vpc](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_egress_rule) | resource |
| [aws_vpc_security_group_egress_rule.frontend_vpc](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_egress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.backend_cluster](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.backend_from_frontend](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.frontend_https](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| <a name="input_ami_id"></a> [ami\_id](#input\_ami\_id) | AMI for Chef nodes. Placeholder default so plans work without AWS API calls; override for a real apply. | `string` | `"ami-0123456789abcdef0"` | no |
| <a name="input_aws_region"></a> [aws\_region](#input\_aws\_region) | n/a | `string` | `"eu-central-1"` | no |
| <a name="input_backend_count"></a> [backend\_count](#input\_backend\_count) | Number of Chef backend nodes (PostgreSQL / Elasticsearch / leader election; HA needs 3). | `number` | `3` | no |
| <a name="input_backend_instance_type"></a> [backend\_instance\_type](#input\_backend\_instance\_type) | n/a | `string` | `"m5.large"` | no |
| <a name="input_frontend_count"></a> [frontend\_count](#input\_frontend\_count) | Number of Chef Infra Server frontends (HA needs >= 2). | `number` | `3` | no |
| <a name="input_frontend_instance_type"></a> [frontend\_instance\_type](#input\_frontend\_instance\_type) | n/a | `string` | `"m5.large"` | no |
| <a name="input_mock"></a> [mock](#input\_mock) | Skip credential/account validation only; this does not mock AWS API calls. | `bool` | `false` | no |
| <a name="input_name"></a> [name](#input\_name) | Name prefix for all resources. | `string` | `"chef-ha"` | no |
| <a name="input_tags"></a> [tags](#input\_tags) | n/a | `map(string)` | `{}` | no |
| <a name="input_vpc_cidr"></a> [vpc\_cidr](#input\_vpc\_cidr) | CIDR block of the VPC. | `string` | `"10.0.0.0/16"` | no |

## Outputs

| Name | Description |
|------|-------------|
| <a name="output_backend_ids"></a> [backend\_ids](#output\_backend\_ids) | n/a |
| <a name="output_frontend_ids"></a> [frontend\_ids](#output\_frontend\_ids) | n/a |
| <a name="output_lb_dns_name"></a> [lb\_dns\_name](#output\_lb\_dns\_name) | n/a |
| <a name="output_vpc_id"></a> [vpc\_id](#output\_vpc\_id) | n/a |
<!-- END_TF_DOCS -->

## Flow

```mermaid
flowchart LR
    A[request.txt / input.txt] --> B[terra_diagram.py generate]
    B --> C[terraform/*.tf]
    C --> H[pre-commit: terraform-docs + update_readme.py]
    H --> R[README: overview PNG + mermaid + module docs]
    C --> D[offline-validate / mock-test / security]
    D --> E[plan-oidc via GitHub OIDC, no apply]
    R --> P[docs workflow: refreshes same-repository PRs]
```

## Usage

```bash
pip install pre-commit && pre-commit install          # also install Terraform, terraform-docs and draw.io Desktop
pre-commit run -a                                     # refresh and check all files
python scripts/update_readme.py && python scripts/export_overview.py
python scripts/drawio_diagram.py plan.json out.drawio --account dev --region eu-central-1
python -m unittest discover tests
```

### Copilot architecture factory

Use the repository's [Terraform Architect custom agent](.github/agents/terraform-architect.agent.md)
to interpret requests and author Terraform. Python validates the proposed JSON model,
compares it and renders diagrams; it does not interpret natural language or replace
Terraform state. Install `python -m pip install -r requirements.txt` for repository comparison.

```bash
python scripts/factory.py validate examples/architecture.json
python scripts/factory.py diff examples/architecture.json examples/architecture.json
python scripts/factory.py mermaid examples/architecture.json /tmp/model.md
python scripts/factory.py drawio examples/architecture.json /tmp/model.drawio
python scripts/factory.py generate examples/architecture.json /tmp/generated.tf
python scripts/factory.py compare-repos https://github.com/terraform-aws-modules/terraform-aws-vpc https://github.com/terraform-aws-modules/terraform-aws-security-group
terraform show -json tfplan > plan.json
python scripts/factory.py plan-report plan.json
```

The model generator supports only VPC, subnet and bucket examples; other Terraform is
authored by Copilot. Model diffs and diagrams are not real plans. A real plan report
warns on deletions and replacements without blocking CI; plan files may contain secrets
and should not be committed. Repository comparison is static and unauthenticated;
it never executes downloaded code. See [architecture details](docs/ARCHITECTURE.md).

See [AGENTS.md](AGENTS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

On headless Linux PNG export also requires `xvfb-run`. Use draw.io Desktop 32.7.4 for
consistent exports; set `DRAWIO` if its executable is not on `PATH`. The docs workflow
uses the source-based mock inventory; it does not create, upload, or delete tfplan
artifacts. terraform-docs reads configuration directly and needs no Terraform init.
For same-repository PRs, the workflow commits refreshed docs to the PR branch. A commit
made with `GITHUB_TOKEN` does not trigger other workflows; rerun the PR checks for that
commit as needed. Fork PRs must commit their own generated files.

Text description → Terraform → `validate` + security scan → `plan` → Mermaid diagram.

1. Write `input.txt` (see `examples/input.txt`).
2. CI (`.github/workflows/plan.yml`) generates `terraform/generated.tf`, validates, scans with checkov, plans and publishes `docs/diagram.md`.
3. Auth is GitHub OIDC only (see `aws-oidc-trust.md`); no static AWS keys. Multi-account via `accounts/registry.json`.
4. Without an authorized role, the workflow runs mock-provider tests and renders a
   source inventory instead of running a plan. Setting `mock=true` alone does not
   guarantee that Terraform makes no AWS calls. Authenticated plans in `plan.yml`
   run only on manual dispatch from `master` or `develop`.

Local: `python3 scripts/terra_diagram.py generate examples/input.txt terraform/generated.tf` and `python3 -m unittest discover tests`.
