variable "project_name" {
  type    = string
  default = "job-tracker"
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "azs" {
  type    = list(string)
  default = ["us-east-1a", "us-east-1b"]
}

variable "public_subnet_cidrs" {
  type    = list(string)
  default = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  type    = list(string)
  default = ["10.0.11.0/24", "10.0.12.0/24"]
}

variable "allowed_hosts" {
  type        = string
  description = "Comma-separated ALLOWED_HOSTS for Django, e.g. your ALB/CloudFront domain"
  default     = "*" # tighten this once you know your CloudFront domain
}

variable "db_name" {
  type    = string
  default = "app_db"
}

variable "db_username" {
  type    = string
  default = "app_user"
}

variable "db_password" {
  type        = string
  sensitive   = true
  description = "Set via terraform.tfvars (gitignored) or TF_VAR_db_password env var"
}

variable "django_secret_key" {
  type        = string
  sensitive   = true
  description = "Set via terraform.tfvars (gitignored) or TF_VAR_django_secret_key env var"
}
