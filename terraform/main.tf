terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Uncomment once you've created an S3 bucket + DynamoDB table for remote state.
  # backend "s3" {
  #   bucket         = "your-terraform-state-bucket"
  #   key            = "job-tracker/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "terraform-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region
}

# --- Secrets: created in Secrets Manager, injected into the ECS task ---
resource "aws_secretsmanager_secret" "django_secret_key" {
  name = "${var.project_name}-django-secret-key"
}

resource "aws_secretsmanager_secret_version" "django_secret_key" {
  secret_id     = aws_secretsmanager_secret.django_secret_key.id
  secret_string = var.django_secret_key
}

resource "aws_secretsmanager_secret" "db_password" {
  name = "${var.project_name}-db-password"
}

resource "aws_secretsmanager_secret_version" "db_password" {
  secret_id     = aws_secretsmanager_secret.db_password.id
  secret_string = var.db_password
}

module "vpc" {
  source               = "./modules/vpc"
  project_name         = var.project_name
  azs                  = var.azs
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
}

module "ecr" {
  source       = "./modules/ecr"
  project_name = var.project_name
}

module "alb" {
  source            = "./modules/alb"
  project_name      = var.project_name
  vpc_id            = module.vpc.vpc_id
  public_subnet_ids = module.vpc.public_subnet_ids
}

# NOTE: there's a chicken-and-egg dependency between ECS's security group
# and RDS/ElastiCache needing to reference it. We break the cycle by
# creating a standalone SG here that ECS also uses, rather than nesting
# it inside the ecs module. Simpler alternative for learning purposes;
# a production setup might use aws_security_group_rule resources instead.
resource "aws_security_group" "ecs_tasks" {
  name_prefix = "${var.project_name}-ecs-"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [module.alb.security_group_id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

module "rds" {
  source                 = "./modules/rds"
  project_name           = var.project_name
  vpc_id                 = module.vpc.vpc_id
  private_subnet_ids     = module.vpc.private_subnet_ids
  ecs_security_group_id  = aws_security_group.ecs_tasks.id
  db_name                = var.db_name
  db_username             = var.db_username
  db_password             = var.db_password
}

module "elasticache" {
  source                 = "./modules/elasticache"
  project_name           = var.project_name
  vpc_id                 = module.vpc.vpc_id
  private_subnet_ids     = module.vpc.private_subnet_ids
  ecs_security_group_id  = aws_security_group.ecs_tasks.id
}

module "ecs" {
  source                  = "./modules/ecs"
  project_name            = var.project_name
  aws_region              = var.aws_region
  vpc_id                  = module.vpc.vpc_id
  private_subnet_ids      = module.vpc.private_subnet_ids
  alb_security_group_id   = module.alb.security_group_id
  security_group_id       = aws_security_group.ecs_tasks.id
  target_group_arn        = module.alb.target_group_arn
  container_image         = "${module.ecr.repository_url}:latest"
  allowed_hosts           = var.allowed_hosts
  db_host                 = module.rds.endpoint
  db_name                 = var.db_name
  db_username              = var.db_username
  redis_host               = module.elasticache.endpoint
  secret_key_arn           = aws_secretsmanager_secret.django_secret_key.arn
  db_password_secret_arn   = aws_secretsmanager_secret.db_password.arn
}

module "cloudfront" {
  source       = "./modules/cloudfront"
  project_name = var.project_name
  alb_dns_name = module.alb.dns_name
}
