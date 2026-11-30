resource "aws_security_group" "frontend" {
  name        = "${var.name}-frontend"
  description = "Chef Infra Server frontends"
  vpc_id      = aws_vpc.this.id
  tags        = local.tags
}

resource "aws_security_group" "backend" {
  name        = "${var.name}-backend"
  description = "Chef backend cluster"
  vpc_id      = aws_vpc.this.id
  tags        = local.tags
}

resource "aws_vpc_security_group_ingress_rule" "frontend_https" {
  security_group_id = aws_security_group.frontend.id
  description       = "HTTPS from inside the VPC (NLB and clients)"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = var.vpc_cidr
}

resource "aws_vpc_security_group_egress_rule" "frontend_vpc" {
  security_group_id = aws_security_group.frontend.id
  description       = "All traffic to the VPC"
  ip_protocol       = "-1"
  cidr_ipv4         = var.vpc_cidr
}

resource "aws_vpc_security_group_egress_rule" "backend_vpc" {
  security_group_id = aws_security_group.backend.id
  description       = "All traffic to the VPC"
  ip_protocol       = "-1"
  cidr_ipv4         = var.vpc_cidr
}

# PostgreSQL, Elasticsearch, etcd and leader-election ports.
resource "aws_vpc_security_group_ingress_rule" "backend_from_frontend" {
  for_each                     = toset(["5432", "9200", "9300", "2379", "2380", "7331"])
  security_group_id            = aws_security_group.backend.id
  description                  = "Chef backend port ${each.key} from frontends"
  ip_protocol                  = "tcp"
  from_port                    = tonumber(each.key)
  to_port                      = tonumber(each.key)
  referenced_security_group_id = aws_security_group.frontend.id
}

resource "aws_vpc_security_group_ingress_rule" "backend_cluster" {
  security_group_id            = aws_security_group.backend.id
  description                  = "Backend cluster peer traffic"
  ip_protocol                  = "-1"
  referenced_security_group_id = aws_security_group.backend.id
}
