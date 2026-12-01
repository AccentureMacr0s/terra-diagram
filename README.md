# terra-diagram

![Conceptual AWS architecture overview](docs/overview.png)

Use `request.txt` as the canonical input to the interactive Copilot Architect. The
documented workflow is request.txt -> Architect -> proposed architecture model ->
Terraform HCL -> validation -> diagrams. A model is not full Terraform generation.
CI validates the HCL committed by Copilot; it does not invoke the interactive agent or
generate HCL.
The separate deterministic DSL generator supports only the resource types listed below.

The [editable overview](docs/overview.drawio) is a **conceptual offline approximation**
of Terraform source, not a saved plan or deployed infrastructure. It shows Windows
Remote Desktop Services, not Amazon RDS databases. Dashed connections require manual
verification; the external AD and SQL database are not provisioned.

## Windows RDS example

The configuration replaces the previous Chef HA example. It creates a VPC across two
AZs, a public TCP 443 NLB, private EC2 instances for two RD Gateways, two Connection
Brokers and two Session Hosts, NAT gateways, SSM instance roles and a static Site-to-Site
VPN to an existing AD network. TLS passes through the NLB to the gateways; RDP 3389 is
not exposed publicly. The servers share a security group permitting all peer traffic
and outbound traffic to the specified AD network: narrow these after integration.

**Not a working RDS deployment:** Windows roles, AD domain join, gateway certificates,
DNS records, RD CAP/RAP, MFA, licensing/CALs, collections, broker HA, external SQL and
monitoring are not configured. Configure both VPN tunnels and return routes on the
customer gateway, firewall rules for AD/DNS and SQL, and DNS forwarding for AWS/SSM
endpoints on the existing AD DNS servers. Ensure the external SQL database is reachable
via the permitted on-premises CIDR. NLB TCP checks establish only port availability,
not RDS service health. Public HTTPS must be restricted to approved clients.

Before any real use, supply a Windows AMI and the required network/AD variables shown
below; use distinct non-overlapping CIDRs, a real domain, licensed Windows/RDS, and
two AZs in the selected region. Static VPN secrets and plan contents can appear in
Terraform state: use a secured encrypted remote backend and restrict access. No backend
is provisioned here. Two EC2 instances alone do not provide configured RDS broker HA.
Review networking, resilience, backups, costs, and security with your administrator.
An actual plan against existing Chef state may include destructive changes.

A CloudWatch alarm monitors unhealthy RD Gateway NLB targets over two one-minute
periods. It has no notification actions; configure an approved notification target
separately if alerts are required.

## Architecture

The following Mermaid graph shows approximate static Terraform references, not resource
changes. `count` and `for_each` instance counts are unresolved in a source inventory.

<!-- BEGIN_DIAGRAM -->
```mermaid
graph LR
  n0["aws_iam_role<br/>node"]
  n1["aws_iam_role_policy_attachment<br/>ssm"]
  n2["aws_iam_instance_profile<br/>node"]
  n3["aws_instance<br/>gateway (count: unresolved)"]
  n4["aws_instance<br/>broker (count: unresolved)"]
  n5["aws_instance<br/>session_host (count: unresolved)"]
  n6["aws_lb<br/>gateway"]
  n7["aws_lb_target_group<br/>gateway"]
  n8["aws_lb_target_group_attachment<br/>gateway (count: unresolved)"]
  n9["aws_lb_listener<br/>gateway"]
  n10["aws_cloudwatch_metric_alarm<br/>gateway_unhealthy"]
  n11["aws_vpc<br/>this"]
  n12["aws_default_security_group<br/>this"]
  n13["aws_vpc_dhcp_options<br/>ad"]
  n14["aws_vpc_dhcp_options_association<br/>ad"]
  n15["aws_internet_gateway<br/>this"]
  n16["aws_subnet<br/>public (count: unresolved)"]
  n17["aws_subnet<br/>private (count: unresolved)"]
  n18["aws_route_table<br/>public"]
  n19["aws_route<br/>public_internet"]
  n20["aws_route_table_association<br/>public (count: unresolved)"]
  n21["aws_eip<br/>nat (count: unresolved)"]
  n22["aws_nat_gateway<br/>this (count: unresolved)"]
  n23["aws_route_table<br/>private (count: unresolved)"]
  n24["aws_route<br/>private_internet (count: unresolved)"]
  n25["aws_route_table_association<br/>private (count: unresolved)"]
  n26["aws_vpn_gateway<br/>this"]
  n27["aws_customer_gateway<br/>this"]
  n28["aws_vpn_connection<br/>ad"]
  n29["aws_vpn_connection_route<br/>ad"]
  n30["aws_route<br/>private_ad (count: unresolved)"]
  n31["aws_cloudwatch_log_group<br/>flow"]
  n32["aws_iam_role<br/>flow"]
  n33["aws_iam_role_policy<br/>flow"]
  n34["aws_flow_log<br/>this"]
  n35["aws_security_group<br/>nlb"]
  n36["aws_security_group<br/>servers"]
  n37["aws_vpc_security_group_ingress_rule<br/>nlb_https"]
  n38["aws_vpc_security_group_egress_rule<br/>nlb_gateway"]
  n39["aws_vpc_security_group_ingress_rule<br/>gateway_https"]
  n40["aws_vpc_security_group_ingress_rule<br/>server_peer"]
  n41["aws_vpc_security_group_ingress_rule<br/>ad_rpc_endpoint"]
  n42["aws_vpc_security_group_ingress_rule<br/>ad_rpc_dynamic"]
  n43["aws_vpc_security_group_egress_rule<br/>server_peer"]
  n44["aws_vpc_security_group_egress_rule<br/>server_ad"]
  n45["aws_vpc_security_group_egress_rule<br/>server_https"]
  n1 --> n0
  n2 --> n0
  n3 --> n2
  n3 --> n36
  n3 --> n17
  n4 --> n2
  n4 --> n36
  n4 --> n17
  n5 --> n2
  n5 --> n36
  n5 --> n17
  n6 --> n35
  n6 --> n16
  n7 --> n11
  n8 --> n3
  n8 --> n7
  n9 --> n6
  n9 --> n7
  n10 --> n6
  n10 --> n7
  n12 --> n11
  n14 --> n11
  n14 --> n13
  n15 --> n11
  n16 --> n11
  n17 --> n11
  n18 --> n11
  n19 --> n15
  n19 --> n18
  n20 --> n18
  n20 --> n16
  n22 --> n21
  n22 --> n15
  n22 --> n16
  n23 --> n11
  n24 --> n22
  n24 --> n23
  n25 --> n23
  n25 --> n17
  n26 --> n11
  n28 --> n27
  n28 --> n26
  n29 --> n28
  n30 --> n23
  n30 --> n26
  n33 --> n31
  n33 --> n32
  n34 --> n31
  n34 --> n32
  n34 --> n11
  n35 --> n11
  n36 --> n11
  n37 --> n35
  n38 --> n35
  n38 --> n36
  n39 --> n35
  n39 --> n36
  n40 --> n36
  n41 --> n36
  n42 --> n36
  n43 --> n36
  n44 --> n36
  n45 --> n36
```

[Open the editable draw.io version](docs/architecture.drawio)
<!-- END_DIAGRAM -->

The generic draw.io file uses AWS (aws4) icons with Cloud > Account > Region groups;
grouping does not assert VPC containment or physical connectivity.

## Terraform module docs

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| <a name="requirement_terraform"></a> [terraform](#requirement\_terraform) | >= 1.7.0 |
| <a name="requirement_aws"></a> [aws](#requirement\_aws) | ~> 5.0 |

## Providers

| Name | Version |
|------|---------|
| <a name="provider_aws"></a> [aws](#provider\_aws) | ~> 5.0 |

## Modules

No modules.

## Resources

| Name | Type |
|------|------|
| [aws_cloudwatch_log_group.flow](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/cloudwatch_log_group) | resource |
| [aws_cloudwatch_metric_alarm.gateway_unhealthy](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/cloudwatch_metric_alarm) | resource |
| [aws_customer_gateway.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/customer_gateway) | resource |
| [aws_default_security_group.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/default_security_group) | resource |
| [aws_eip.nat](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/eip) | resource |
| [aws_flow_log.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/flow_log) | resource |
| [aws_iam_instance_profile.node](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_instance_profile) | resource |
| [aws_iam_role.flow](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role) | resource |
| [aws_iam_role.node](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role) | resource |
| [aws_iam_role_policy.flow](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role_policy) | resource |
| [aws_iam_role_policy_attachment.ssm](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/iam_role_policy_attachment) | resource |
| [aws_instance.broker](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/instance) | resource |
| [aws_instance.gateway](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/instance) | resource |
| [aws_instance.session_host](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/instance) | resource |
| [aws_internet_gateway.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/internet_gateway) | resource |
| [aws_lb.gateway](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb) | resource |
| [aws_lb_listener.gateway](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb_listener) | resource |
| [aws_lb_target_group.gateway](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb_target_group) | resource |
| [aws_lb_target_group_attachment.gateway](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lb_target_group_attachment) | resource |
| [aws_nat_gateway.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/nat_gateway) | resource |
| [aws_route.private_ad](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route) | resource |
| [aws_route.private_internet](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route) | resource |
| [aws_route.public_internet](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route) | resource |
| [aws_route_table.private](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route_table) | resource |
| [aws_route_table.public](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route_table) | resource |
| [aws_route_table_association.private](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route_table_association) | resource |
| [aws_route_table_association.public](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/route_table_association) | resource |
| [aws_security_group.nlb](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/security_group) | resource |
| [aws_security_group.servers](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/security_group) | resource |
| [aws_subnet.private](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/subnet) | resource |
| [aws_subnet.public](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/subnet) | resource |
| [aws_vpc.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc) | resource |
| [aws_vpc_dhcp_options.ad](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_dhcp_options) | resource |
| [aws_vpc_dhcp_options_association.ad](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_dhcp_options_association) | resource |
| [aws_vpc_security_group_egress_rule.nlb_gateway](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_egress_rule) | resource |
| [aws_vpc_security_group_egress_rule.server_ad](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_egress_rule) | resource |
| [aws_vpc_security_group_egress_rule.server_https](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_egress_rule) | resource |
| [aws_vpc_security_group_egress_rule.server_peer](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_egress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.ad_rpc_dynamic](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.ad_rpc_endpoint](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.gateway_https](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.nlb_https](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpc_security_group_ingress_rule.server_peer](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule) | resource |
| [aws_vpn_connection.ad](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpn_connection) | resource |
| [aws_vpn_connection_route.ad](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpn_connection_route) | resource |
| [aws_vpn_gateway.this](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpn_gateway) | resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| <a name="input_ad_dns_ips"></a> [ad\_dns\_ips](#input\_ad\_dns\_ips) | Existing AD DNS resolver addresses reachable over the VPN. | `list(string)` | n/a | yes |
| <a name="input_ad_domain_name"></a> [ad\_domain\_name](#input\_ad\_domain\_name) | Existing Active Directory DNS domain. | `string` | n/a | yes |
| <a name="input_availability_zones"></a> [availability\_zones](#input\_availability\_zones) | Two distinct availability zones in the selected region. | `list(string)` | n/a | yes |
| <a name="input_aws_region"></a> [aws\_region](#input\_aws\_region) | n/a | `string` | `"eu-central-1"` | no |
| <a name="input_client_cidr"></a> [client\_cidr](#input\_client\_cidr) | IPv4 CIDR allowed to reach RD Gateway via TCP 443; do not use 0.0.0.0/0. | `string` | n/a | yes |
| <a name="input_customer_gateway_ip"></a> [customer\_gateway\_ip](#input\_customer\_gateway\_ip) | Public IPv4 address of the existing on-premises VPN device. | `string` | n/a | yes |
| <a name="input_instance_type"></a> [instance\_type](#input\_instance\_type) | EC2 instance type for each RDS role; size for your workload. | `string` | `"m5.large"` | no |
| <a name="input_mock"></a> [mock](#input\_mock) | Skip credential/account validation only; this does not mock AWS API calls. | `bool` | `false` | no |
| <a name="input_name"></a> [name](#input\_name) | Name prefix (at most 20 characters for load balancer names). | `string` | `"windows-rds"` | no |
| <a name="input_on_prem_cidr"></a> [on\_prem\_cidr](#input\_on\_prem\_cidr) | On-premises network CIDR including Active Directory and DNS; no overlap with VPC. | `string` | n/a | yes |
| <a name="input_tags"></a> [tags](#input\_tags) | n/a | `map(string)` | `{}` | no |
| <a name="input_vpc_cidr"></a> [vpc\_cidr](#input\_vpc\_cidr) | VPC CIDR; must not overlap the on-premises network. | `string` | `"10.40.0.0/16"` | no |
| <a name="input_windows_ami_id"></a> [windows\_ami\_id](#input\_windows\_ami\_id) | Windows Server AMI ID for the selected region; must have the SSM agent. | `string` | n/a | yes |

## Outputs

| Name | Description |
|------|-------------|
| <a name="output_broker_ids"></a> [broker\_ids](#output\_broker\_ids) | n/a |
| <a name="output_gateway_ids"></a> [gateway\_ids](#output\_gateway\_ids) | n/a |
| <a name="output_gateway_nlb_dns_name"></a> [gateway\_nlb\_dns\_name](#output\_gateway\_nlb\_dns\_name) | Create a DNS record pointing the gateway hostname at this NLB. |
| <a name="output_session_host_ids"></a> [session\_host\_ids](#output\_session\_host\_ids) | n/a |
| <a name="output_vpc_id"></a> [vpc\_id](#output\_vpc\_id) | n/a |
| <a name="output_vpn_connection_id"></a> [vpn\_connection\_id](#output\_vpn\_connection\_id) | n/a |
<!-- END_TF_DOCS -->

## Flow

```mermaid
flowchart LR
    A[request.txt] --> B[Copilot Terraform Architect]
    B --> M[Proposed architecture model]
    M --> C[Terraform HCL authored by Copilot]
    C --> H[pre-commit: terraform-docs + update_readme.py]
    H --> R[README: overview PNG + mermaid + module docs]
    C --> D[offline-validate / mock-test / security]
    D --> E[Optional manual plan-oidc, no apply]
    M --> G[Model diagrams]
    R --> P[docs workflow: refreshes same-repository PRs]
```

## Usage

```bash
python -m pip install -r requirements-dev.txt         # also install Terraform >= 1.7, terraform-docs and draw.io Desktop
pre-commit install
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
terraform show -json tfplan | python scripts/factory.py plan-report -
```

The model generator supports only VPC, subnet and bucket examples; other Terraform is
authored by Copilot. Model diffs and diagrams are not real plans. A real plan report
counts action types, sensitive and unknown changes without exposing values, names or
addresses; updates can also be destructive. It is not a security or cost analysis.
Plan files, JSON and diagrams derived from them may contain secrets: never commit or
upload them. Repository comparison is static and unauthenticated;
it never executes downloaded code. See [architecture details](docs/ARCHITECTURE.md).

### Deterministic DSL (not AI)

`python scripts/terra_diagram.py generate examples/input.txt out.tf` accepts one
declaration per line, with lowercase names and the following types:

| Type | Attributes | Terraform generated |
|---|---|---|
| `vpc` | `cidr` optional | VPC and default security group |
| `subnet` | `vpc` required, `cidr` optional | Private subnet referencing the named VPC |
| `bucket` | none | S3 bucket, access block, encryption and versioning |
| `security_group` | `vpc` required | Security group with no rules referencing the named VPC |
| `log_group` | `retention` required | CloudWatch log group with specified retention days |

`vpc` and `subnet` retain their existing defaults when `cidr` is omitted. VPC names
in references must exist in the surrounding Terraform configuration. Values, duplicate
attributes and unknown types are validated; unsupported natural-language descriptions
are not interpreted. The JSON-model generator is a separate, smaller legacy subset.

See [AGENTS.md](AGENTS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

For Linux x86_64, install Terraform >= 1.7, Python with `venv`, `curl`, `tar`,
`sha256sum`, `dpkg-deb`, and, for headless use, `xvfb-run` and `xauth`. Then install
the pinned Python, terraform-docs and draw.io tools locally without root:

```bash
bash scripts/setup_dev_tools.sh
source .dev-tools/venv/bin/activate
export PATH="$PWD/.dev-tools/bin:$PATH"
export DRAWIO="$PWD/.dev-tools/drawio-32.7.4/opt/drawio/drawio"
pre-commit install
pre-commit run -a
```

The draw.io Electron binary also needs its system libraries; install missing libraries
reported by `ldd "$DRAWIO"` using your OS package manager. On other platforms install
terraform-docs 0.19.0 and draw.io Desktop 32.7.4 manually and set `DRAWIO` if its
executable is not on `PATH`. The read-only docs workflow
uses the source-based inventory; it does not create, upload, or delete tfplan
artifacts. terraform-docs reads configuration directly and needs no Terraform init.
All PR authors must regenerate and commit documentation themselves; CI checks for a
clean generated diff and never pushes PR-generated code.

1. Edit `request.txt`, then interactively ask the Terraform Architect custom agent to
   interpret it, inspect existing infrastructure, and propose the change and its risks.
2. Have the agent update and validate the proposed JSON model, author HCL, review its
   diff, run validation, and generate model diagrams. Commit the reviewed HCL and model.
3. CI validates and scans the **committed HCL**, runs native mock-provider tests and
   renders both an approximate source inventory and a sanitized diagram from the
   `plan_offline` mock test plan. The mock diagram groups instances, omits values and
   uses approximate source references for edges; it is not an AWS plan. CI does not invoke Copilot. The old
   `input.txt` text parser is an optional legacy CLI, not part of this pipeline.
4. Optionally dispatch `plan-oidc` on protected `master` with a verified dev/test profile.
   The workflow produces a one-day value-free report artifact, not a raw plan or plan
   diagram. Review a real plan privately; never automatically apply. See
   [OIDC setup](aws-oidc-trust.md) for access and approval limitations; prod is disabled.

Model diagrams are proposals; source inventories are approximations, not plans or proof
of deployed state. Real plan diagrams show configuration references, not verified
runtime network topology; state-only diagrams and full HCL evaluation are not supported.
Mock tests require Terraform >= 1.7. Setting `mock=true` alone does
not prevent AWS calls. `accounts/registry.json` contains example IDs, not real accounts.

Authenticated CI plans require repository/environment variables `RDS_AVAILABILITY_ZONES`
(JSON list), `RDS_WINDOWS_AMI_ID`, `RDS_CLIENT_CIDR`, `RDS_CUSTOMER_GATEWAY_IP`,
`RDS_ON_PREM_CIDR`, `RDS_AD_DOMAIN_NAME` and `RDS_AD_DNS_IPS` (JSON list). These values
must describe your own network; the mock tests use documentation-only addresses.
The checked-in configuration does not configure a remote state backend. Configure and
secure the correct existing state backend before expecting a plan to reflect deployed
infrastructure; otherwise a fresh runner plans against empty local state.
