# Offline Terraform source inventory (not a plan)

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
