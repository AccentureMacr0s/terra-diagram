mock_provider "aws" {}

run "plan_offline" {
  command = plan

  assert {
    condition     = aws_vpc.this.cidr_block == var.vpc_cidr
    error_message = "VPC CIDR must match the configured value"
  }

  assert {
    condition     = length(aws_subnet.private) > 0 && alltrue([for subnet in aws_subnet.private : !subnet.map_public_ip_on_launch])
    error_message = "Private subnets must not assign public IPs"
  }
}
