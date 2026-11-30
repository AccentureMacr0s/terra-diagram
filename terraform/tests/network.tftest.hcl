mock_provider "aws" {}

run "network_plan" {
  command = plan

  assert {
    condition     = aws_vpc.main.cidr_block == "10.0.0.0/16"
    error_message = "VPC CIDR changed unexpectedly"
  }

  assert {
    condition     = aws_subnet.private_a.map_public_ip_on_launch == false
    error_message = "Private subnet must not assign public IPs"
  }
}
