mock_provider "aws" {}

variables {
  availability_zones  = ["eu-central-1a", "eu-central-1b"]
  windows_ami_id      = "ami-0123456789abcdef0"
  client_cidr         = "198.51.100.0/24"
  customer_gateway_ip = "203.0.113.1"
  on_prem_cidr        = "10.80.0.0/16"
  ad_domain_name      = "example.internal"
  ad_dns_ips          = ["10.80.0.10", "10.80.0.11"]
}

run "plan_offline" {
  command = plan

  assert {
    condition     = aws_vpc.this.cidr_block == var.vpc_cidr
    error_message = "VPC CIDR must match the configured value"
  }

  assert {
    condition     = length(aws_subnet.private) == 2 && alltrue([for subnet in aws_subnet.private : !subnet.map_public_ip_on_launch])
    error_message = "Two private subnets must not assign public IPs"
  }
  assert {
    condition     = length(aws_instance.gateway) == 2 && length(aws_instance.broker) == 2 && length(aws_instance.session_host) == 2 && alltrue([for instance in concat(aws_instance.gateway, aws_instance.broker, aws_instance.session_host) : !instance.associate_public_ip_address])
    error_message = "Two of each RDS server role must be private."
  }
  assert {
    condition     = aws_lb_listener.gateway.port == 443 && aws_lb_listener.gateway.protocol == "TCP" && aws_vpc_security_group_ingress_rule.nlb_https.cidr_ipv4 == var.client_cidr
    error_message = "The NLB must expose only restricted HTTPS via TCP 443."
  }
  assert {
    condition     = aws_vpn_connection.ad.static_routes_only && aws_vpn_connection_route.ad.destination_cidr_block == var.on_prem_cidr && alltrue([for route in aws_route.private_ad : route.destination_cidr_block == var.on_prem_cidr])
    error_message = "The VPN and both private route tables must route to the AD network."
  }
}
