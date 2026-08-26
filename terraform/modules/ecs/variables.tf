variable "project_name" { type = string }
variable "aws_region" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet_ids" { type = list(string) }
variable "alb_security_group_id" { type = string }
variable "target_group_arn" { type = string }
variable "container_image" { type = string }
variable "security_group_id" { type = string }
variable "task_cpu" {
  type    = string
  default = "256"
}
variable "task_memory" {
  type    = string
  default = "512"
}
variable "desired_count" {
  type    = number
  default = 1
}
variable "allowed_hosts" { type = string }
variable "db_host" { type = string }
variable "db_name" { type = string }
variable "db_username" { type = string }
variable "redis_host" { type = string }
variable "secret_key_arn" {
  type      = string
  sensitive = true
}
variable "db_password_secret_arn" {
  type      = string
  sensitive = true
}
