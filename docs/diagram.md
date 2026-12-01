# Offline Terraform source inventory (not a plan)

```mermaid
graph LR
  n0["aws_iam_role<br/>node"]
  n1["aws_iam_role_policy_attachment<br/>ssm"]
  n2["aws_iam_instance_profile<br/>node"]
  n3["aws_instance<br/>gateway"]
  n4["aws_instance<br/>broker"]
  n5["aws_instance<br/>session_host"]
  n6["aws_lb<br/>gateway"]
  n7["aws_lb_target_group<br/>gateway"]
  n8["aws_lb_target_group_attachment<br/>gateway"]
  n9["aws_lb_listener<br/>gateway"]
  n10["aws_vpc<br/>this"]
  n11["aws_default_security_group<br/>this"]
  n12["aws_vpc_dhcp_options<br/>ad"]
  n13["aws_vpc_dhcp_options_association<br/>ad"]
  n14["aws_internet_gateway<br/>this"]
  n15["aws_subnet<br/>public"]
  n16["aws_subnet<br/>private"]
  n17["aws_route_table<br/>public"]
  n18["aws_route<br/>public_internet"]
  n19["aws_route_table_association<br/>public"]
  n20["aws_eip<br/>nat"]
  n21["aws_nat_gateway<br/>this"]
  n22["aws_route_table<br/>private"]
  n23["aws_route<br/>private_internet"]
  n24["aws_route_table_association<br/>private"]
  n25["aws_vpn_gateway<br/>this"]
  n26["aws_customer_gateway<br/>this"]
  n27["aws_vpn_connection<br/>ad"]
  n28["aws_vpn_connection_route<br/>ad"]
  n29["aws_route<br/>private_ad"]
  n30["aws_cloudwatch_log_group<br/>flow"]
  n31["aws_iam_role<br/>flow"]
  n32["aws_iam_role_policy<br/>flow"]
  n33["aws_flow_log<br/>this"]
  n34["aws_security_group<br/>nlb"]
  n35["aws_security_group<br/>servers"]
  n36["aws_vpc_security_group_ingress_rule<br/>nlb_https"]
  n37["aws_vpc_security_group_egress_rule<br/>nlb_gateway"]
  n38["aws_vpc_security_group_ingress_rule<br/>gateway_https"]
  n39["aws_vpc_security_group_ingress_rule<br/>server_peer"]
  n40["aws_vpc_security_group_ingress_rule<br/>ad_rpc_endpoint"]
  n41["aws_vpc_security_group_ingress_rule<br/>ad_rpc_dynamic"]
  n42["aws_vpc_security_group_egress_rule<br/>server_peer"]
  n43["aws_vpc_security_group_egress_rule<br/>server_ad"]
  n44["aws_vpc_security_group_egress_rule<br/>server_https"]
  n1 --> n0
  n2 --> n0
  n3 --> n2
  n3 --> n35
  n3 --> n16
  n4 --> n2
  n4 --> n35
  n4 --> n16
  n5 --> n2
  n5 --> n35
  n5 --> n16
  n6 --> n34
  n6 --> n15
  n7 --> n10
  n8 --> n3
  n8 --> n7
  n9 --> n6
  n9 --> n7
  n11 --> n10
  n13 --> n10
  n13 --> n12
  n14 --> n10
  n15 --> n10
  n16 --> n10
  n17 --> n10
  n18 --> n14
  n18 --> n17
  n19 --> n17
  n19 --> n15
  n21 --> n20
  n21 --> n14
  n21 --> n15
  n22 --> n10
  n23 --> n21
  n23 --> n22
  n24 --> n22
  n24 --> n16
  n25 --> n10
  n27 --> n26
  n27 --> n25
  n28 --> n27
  n29 --> n22
  n29 --> n25
  n32 --> n30
  n32 --> n31
  n33 --> n30
  n33 --> n31
  n33 --> n10
  n34 --> n10
  n35 --> n10
  n36 --> n34
  n37 --> n34
  n37 --> n35
  n38 --> n34
  n38 --> n35
  n39 --> n35
  n40 --> n35
  n41 --> n35
  n42 --> n35
  n43 --> n35
  n44 --> n35
```
