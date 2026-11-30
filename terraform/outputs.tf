output "vpc_id" {
  value = aws_vpc.this.id
}

output "lb_dns_name" {
  value = aws_lb.frontend.dns_name
}

output "frontend_ids" {
  value = aws_instance.frontend[*].id
}

output "backend_ids" {
  value = aws_instance.backend[*].id
}
