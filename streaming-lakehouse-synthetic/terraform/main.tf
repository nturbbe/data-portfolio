# Terraform sketch for the cloud equivalent of this synthetic project.
# DESIGN ONLY — never applied, no cloud account used.
terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

variable "bucket_prefix" { type = string, default = "mia-lakehouse-synthetic" }

resource "aws_s3_bucket" "bronze" { bucket = "${var.bucket_prefix}-bronze" }
resource "aws_s3_bucket" "silver" { bucket = "${var.bucket_prefix}-silver" }
resource "aws_s3_bucket" "gold"   { bucket = "${var.bucket_prefix}-gold" }

# Production equivalents not provisioned here: MSK/Kafka topics,
# EMR/Databricks Spark Structured Streaming job, Delta Lake tables,
# Airflow (MWAA) scheduling, IAM roles per layer.
