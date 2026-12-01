output "vpc_id" {
  value = aws_vpc.this.id
}

output "gateway_nlb_dns_name" {
  description = "Create a DNS record pointing the gateway hostname at this NLB."
  value       = aws_lb.gateway.dns_name
}

output "gateway_ids" {
  value = aws_instance.gateway[*].id
}

output "broker_ids" {
  value = aws_instance.broker[*].id
}

output "session_host_ids" {
  value = aws_instance.session_host[*].id
}

output "vpn_connection_id" {
  value = aws_vpn_connection.ad.id
}
