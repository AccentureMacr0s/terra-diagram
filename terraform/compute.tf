resource "aws_iam_role" "node" {
  name = "${var.name}-node"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.node.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "node" {
  name = "${var.name}-node"
  role = aws_iam_role.node.name
}

resource "aws_instance" "gateway" {
  count                       = 2
  ami                         = var.windows_ami_id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.private[count.index].id
  vpc_security_group_ids      = [aws_security_group.servers.id]
  iam_instance_profile        = aws_iam_instance_profile.node.name
  associate_public_ip_address = false
  ebs_optimized               = true
  monitoring                  = true
  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }
  root_block_device {
    encrypted = true
  }
  tags = merge(local.tags, { Name = "${var.name}-gateway-${count.index + 1}", Role = "rd-gateway" })
}

resource "aws_instance" "broker" {
  count                       = 2
  ami                         = var.windows_ami_id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.private[count.index].id
  vpc_security_group_ids      = [aws_security_group.servers.id]
  iam_instance_profile        = aws_iam_instance_profile.node.name
  associate_public_ip_address = false
  ebs_optimized               = true
  monitoring                  = true
  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }
  root_block_device {
    encrypted = true
  }
  tags = merge(local.tags, { Name = "${var.name}-broker-${count.index + 1}", Role = "rd-broker" })
}

resource "aws_instance" "session_host" {
  count                       = 2
  ami                         = var.windows_ami_id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.private[count.index].id
  vpc_security_group_ids      = [aws_security_group.servers.id]
  iam_instance_profile        = aws_iam_instance_profile.node.name
  associate_public_ip_address = false
  ebs_optimized               = true
  monitoring                  = true
  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }
  root_block_device {
    encrypted = true
  }
  tags = merge(local.tags, { Name = "${var.name}-session-${count.index + 1}", Role = "rd-session-host" })
}

resource "aws_lb" "gateway" {
  # checkov:skip=CKV_AWS_91:TCP-only NLB cannot generate NLB TLS access logs; enable gateway logs and VPC flow logs.
  name                             = "${var.name}-gateway"
  internal                         = false
  load_balancer_type               = "network"
  subnets                          = aws_subnet.public[*].id
  security_groups                  = [aws_security_group.nlb.id]
  enable_deletion_protection       = true
  enable_cross_zone_load_balancing = true
  tags                             = local.tags
}

resource "aws_lb_target_group" "gateway" {
  name     = "${var.name}-gateway"
  port     = 443
  protocol = "TCP"
  vpc_id   = aws_vpc.this.id
  health_check {
    protocol = "TCP"
    port     = "443"
  }
  tags = local.tags
}

resource "aws_lb_target_group_attachment" "gateway" {
  count            = 2
  target_group_arn = aws_lb_target_group.gateway.arn
  target_id        = aws_instance.gateway[count.index].id
}

resource "aws_lb_listener" "gateway" {
  load_balancer_arn = aws_lb.gateway.arn
  port              = 443
  protocol          = "TCP"
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.gateway.arn
  }
}

resource "aws_cloudwatch_metric_alarm" "gateway_unhealthy" {
  alarm_name                = "${var.name}-gateway-unhealthy"
  alarm_description         = "RD Gateway target group has unhealthy targets; no notification actions configured."
  namespace                 = "AWS/NetworkELB"
  metric_name               = "UnHealthyHostCount"
  statistic                 = "Maximum"
  period                    = 60
  evaluation_periods        = 2
  threshold                 = 0
  comparison_operator       = "GreaterThanThreshold"
  treat_missing_data        = "missing"
  actions_enabled           = true
  alarm_actions             = []
  ok_actions                = []
  insufficient_data_actions = []
  dimensions = {
    LoadBalancer = aws_lb.gateway.arn_suffix
    TargetGroup  = aws_lb_target_group.gateway.arn_suffix
  }
  tags = local.tags
}
