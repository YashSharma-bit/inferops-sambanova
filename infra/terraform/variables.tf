variable "aws_region" {
  type        = string
  description = "AWS region for multi-region inference deployment"
  default     = "ap-south-1"
}

variable "environment" {
  type        = string
  default     = "prod"
}

variable "cluster_name" {
  type        = string
  default     = "inferops-rdu-eks"
}

variable "vpc_cidr" {
  type        = string
  default     = "10.20.0.0/16"
}

variable "availability_zones" {
  type        = list(string)
  default     = ["ap-south-1a", "ap-south-1b"]
}
