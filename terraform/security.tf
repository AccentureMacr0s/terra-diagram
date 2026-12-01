resource "aws_security_group" "nlb" {
  name        = "${var.name}-nlb"
  description = "Restricted HTTPS access to RDS gateway"
  vpc_id      = aws_vpc.this.id
  tags        = local.tags
}

resource "aws_security_group" "servers" {
  name        = "${var.name}-servers"
  description = "Windows RDS servers, managed through SSM"
  vpc_id      = aws_vpc.this.id
  tags        = local.tags
}

resource "aws_vpc_security_group_ingress_rule" "nlb_https" {
  security_group_id = aws_security_group.nlb.id
  description       = "HTTPS from approved client CIDR"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = var.client_cidr
}

resource "aws_vpc_security_group_egress_rule" "nlb_gateway" {
  security_group_id            = aws_security_group.nlb.id
  description                  = "HTTPS to gateway servers"
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  referenced_security_group_id = aws_security_group.servers.id
}

resource "aws_vpc_security_group_ingress_rule" "gateway_https" {
  security_group_id            = aws_security_group.servers.id
  description                  = "HTTPS from NLB"
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  referenced_security_group_id = aws_security_group.nlb.id
}

resource "aws_vpc_security_group_ingress_rule" "server_peer" {
  security_group_id            = aws_security_group.servers.id
  description                  = "RDS role and Windows RPC traffic between servers"
  ip_protocol                  = "-1"
  referenced_security_group_id = aws_security_group.servers.id
}

resource "aws_vpc_security_group_ingress_rule" "ad_rpc_endpoint" {
  security_group_id = aws_security_group.servers.id
  description       = "Windows RPC endpoint mapper from existing AD network"
  ip_protocol       = "tcp"
  from_port         = 135
  to_port           = 135
  cidr_ipv4         = var.on_prem_cidr
}

resource "aws_vpc_security_group_ingress_rule" "ad_rpc_dynamic" {
  security_group_id = aws_security_group.servers.id
  description       = "Windows dynamic RPC from existing AD network"
  ip_protocol       = "tcp"
  from_port         = 49152
  to_port           = 65535
  cidr_ipv4         = var.on_prem_cidr
}

resource "aws_vpc_security_group_egress_rule" "server_peer" {
  security_group_id            = aws_security_group.servers.id
  description                  = "RDS role and Windows RPC traffic between servers"
  ip_protocol                  = "-1"
  referenced_security_group_id = aws_security_group.servers.id
}

resource "aws_vpc_security_group_egress_rule" "server_ad" {
  security_group_id = aws_security_group.servers.id
  description       = "AD and DNS via VPN; restrict to required ports after integration"
  ip_protocol       = "-1"
  cidr_ipv4         = var.on_prem_cidr
}

resource "aws_vpc_security_group_egress_rule" "server_https" {
  security_group_id = aws_security_group.servers.id
  description       = "HTTPS for SSM and Windows updates via NAT"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}
