variable "name" {
  description = "Name prefix (at most 20 characters for load balancer names)."
  type        = string
  default     = "windows-rds"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,19}$", var.name))
    error_message = "Use lowercase letters, digits and hyphens, beginning with a letter; max 20 characters."
  }
}

variable "vpc_cidr" {
  description = "VPC CIDR; must not overlap the on-premises network."
  type        = string
  default     = "10.40.0.0/16"
}

variable "availability_zones" {
  description = "Two distinct availability zones in the selected region."
  type        = list(string)
  validation {
    condition     = length(var.availability_zones) == 2 && length(toset(var.availability_zones)) == 2
    error_message = "Specify exactly two distinct availability zones."
  }
}

variable "windows_ami_id" {
  description = "Windows Server AMI ID for the selected region; must have the SSM agent."
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type for each RDS role; size for your workload."
  type        = string
  default     = "m5.large"
}

variable "client_cidr" {
  description = "IPv4 CIDR allowed to reach RD Gateway via TCP 443; do not use 0.0.0.0/0."
  type        = string
  validation {
    condition     = can(cidrnetmask(var.client_cidr)) && try(tonumber(split("/", var.client_cidr)[1]) > 0, false)
    error_message = "Specify a restricted IPv4 CIDR, not 0.0.0.0/0."
  }
}

variable "customer_gateway_ip" {
  description = "Public IPv4 address of the existing on-premises VPN device."
  type        = string
  validation {
    condition     = can(cidrnetmask("${var.customer_gateway_ip}/32"))
    error_message = "Specify an IPv4 address."
  }
}

variable "on_prem_cidr" {
  description = "On-premises network CIDR including Active Directory and DNS; no overlap with VPC."
  type        = string
  validation {
    condition     = can(cidrnetmask(var.on_prem_cidr)) && try(tonumber(split("/", var.on_prem_cidr)[1]) > 0, false)
    error_message = "Specify a restricted IPv4 CIDR."
  }
}

variable "ad_domain_name" {
  description = "Existing Active Directory DNS domain."
  type        = string
}

variable "ad_dns_ips" {
  description = "Existing AD DNS resolver addresses reachable over the VPN."
  type        = list(string)
  validation {
    condition     = length(var.ad_dns_ips) >= 1 && length(var.ad_dns_ips) <= 4 && alltrue([for ip in var.ad_dns_ips : can(cidrnetmask("${ip}/32"))])
    error_message = "Specify one to four IPv4 DNS server addresses."
  }
}

variable "tags" {
  type    = map(string)
  default = {}
}
