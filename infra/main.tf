terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# VPC Configuration
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name        = "ai-policy-analyzer-vpc"
    Environment = var.environment
  }
}

resource "aws_subnet" "public" {
  count                   = 3
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.${count.index}.0/24"
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = true

  tags = {
    Name        = "ai-policy-analyzer-public-${count.index}"
    Environment = var.environment
  }
}

# RDS PostgreSQL with pgvector
resource "aws_db_instance" "postgres" {
  identifier             = "ai-policy-analyzer-postgres-${var.environment}"
  engine                 = "postgres"
  engine_version         = "16.0"
  instance_class         = "db.t3.medium"
  allocated_storage      = 100
  max_allocated_storage  = 1000
  storage_type           = "gp3"
  db_name                = "ai_policy_analyzer"
  username               = var.db_username
  password               = var.db_password
  vpc_security_group_ids = [aws_security_group.rds.id]
  db_subnet_group_name   = aws_db_subnet_group.main.name
  publicly_accessible    = false
  skip_final_snapshot    = true

  tags = {
    Name        = "ai-policy-analyzer-postgres"
    Environment = var.environment
  }
}

resource "aws_db_subnet_group" "main" {
  name       = "ai-policy-analyzer-db-subnet-group"
  subnet_ids = aws_subnet.public[*].id

  tags = {
    Name        = "ai-policy-analyzer-db-subnet-group"
    Environment = var.environment
  }
}

# ElastiCache Redis
resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "ai-policy-analyzer-redis-${var.environment}"
  engine               = "redis"
  node_type            = "cache.t3.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379
  security_group_ids   = [aws_security_group.redis.id]
  subnet_group_name    = aws_elasticache_subnet_group.main.name

  tags = {
    Name        = "ai-policy-analyzer-redis"
    Environment = var.environment
  }
}

resource "aws_elasticache_subnet_group" "main" {
  name       = "ai-policy-analyzer-redis-subnet-group"
  subnet_ids = aws_subnet.public[*].id
}

# S3 Buckets
resource "aws_s3_bucket" "documents" {
  bucket = "ai-policy-analyzer-documents-${var.environment}-${random_string.bucket_suffix.result}"

  tags = {
    Name        = "ai-policy-analyzer-documents"
    Environment = var.environment
  }
}

resource "aws_s3_bucket" "exports" {
  bucket = "ai-policy-analyzer-exports-${var.environment}-${random_string.bucket_suffix.result}"

  tags = {
    Name        = "ai-policy-analyzer-exports"
    Environment = var.environment
  }
}

resource "aws_s3_bucket_versioning" "documents" {
  bucket = aws_s3_bucket.documents.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_versioning" "exports" {
  bucket = aws_s3_bucket.exports.id
  versioning_configuration {
    status = "Enabled"
  }
}

# ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "ai-policy-analyzer-${var.environment}"

  tags = {
    Name        = "ai-policy-analyzer-cluster"
    Environment = var.environment
  }
}

# Security Groups
resource "aws_security_group" "rds" {
  name   = "ai-policy-analyzer-rds-sg"
  vpc_id = aws_vpc.main.id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.ecs.id]
  }

  tags = {
    Name        = "ai-policy-analyzer-rds-sg"
    Environment = var.environment
  }
}

resource "aws_security_group" "redis" {
  name   = "ai-policy-analyzer-redis-sg"
  vpc_id = aws_vpc.main.id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.ecs.id]
  }

  tags = {
    Name        = "ai-policy-analyzer-redis-sg"
    Environment = var.environment
  }
}

resource "aws_security_group" "ecs" {
  name   = "ai-policy-analyzer-ecs-sg"
  vpc_id = aws_vpc.main.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "ai-policy-analyzer-ecs-sg"
    Environment = var.environment
  }
}

# Data sources
data "aws_availability_zones" "available" {
  state = "available"
}

# Random suffix for S3 buckets
resource "random_string" "bucket_suffix" {
  length  = 8
  lower   = true
  numeric = true
  special = false
}
