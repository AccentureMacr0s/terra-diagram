# Terraform diagram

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
