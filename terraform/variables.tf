variable "name" {
  description = "Name prefix for all resources."
  type        = string
  default     = "chef-ha"
}

variable "vpc_cidr" {
  description = "CIDR block of the VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "frontend_count" {
  description = "Number of Chef Infra Server frontends (HA needs >= 2)."
  type        = number
  default     = 3
}

variable "backend_count" {
  description = "Number of Chef backend nodes (PostgreSQL / Elasticsearch / leader election; HA needs 3)."
  type        = number
  default     = 3
}

variable "frontend_instance_type" {
  type    = string
  default = "m5.large"
}

variable "backend_instance_type" {
  type    = string
  default = "m5.large"
}

variable "ami_id" {
  description = "AMI for Chef nodes. Placeholder default so plans work without AWS API calls; override for a real apply."
  type        = string
  default     = "ami-0123456789abcdef0"
}

variable "tags" {
  type    = map(string)
  default = {}
}
