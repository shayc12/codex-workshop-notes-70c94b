terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = [local.owner]
}

variable "availability_zone" {
  type = string
  validation {
    condition     = can(regex("^us-east-1[a-z]$", var.availability_zone))
    error_message = "Supply a standard us-east-1 availability zone."
  }
}

variable "bucket_name" {
  type = string
  validation {
    condition     = can(regex("^jblabs-[a-z0-9-]{0,55}[a-z0-9]$", var.bucket_name))
    error_message = "Choose a new globally unique jblabs- bucket name."
  }
}

variable "student_ceiling_arn" {
  type = string
  validation {
    condition     = can(regex("^arn:aws:iam::[0-9]{12}:policy/([A-Za-z0-9+=,.@_-]+/)*StudentCeiling$", var.student_ceiling_arn))
    error_message = "Supply the existing StudentCeiling policy ARN."
  }
}

variable "ssh_public_key_path" {
  type = string
  validation {
    condition     = can(regex("^ssh-(rsa|ed25519) [A-Za-z0-9+/]+=*([^\\n]*)$", trimspace(file(pathexpand(var.ssh_public_key_path)))))
    error_message = "Provide a local OpenSSH RSA or Ed25519 public key file."
  }
}

variable "access_cidrs" {
  type = object({ app = string, ssh = string })
  validation {
    condition     = alltrue([for cidr in values(var.access_cidrs) : can(cidrnetmask(cidr)) && can(regex("/(2[4-9]|3[0-2])$", cidr))])
    error_message = "Supply restricted IPv4 networks (/24 to /32), preferably individual /32 addresses."
  }
}

variable "repo_url" {
  default = "https://github.com/shayc12/codex-workshop-notes-70c94b.git"
  validation {
    condition     = can(regex("^https://github[.]com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+[.]git$", var.repo_url))
    error_message = "Use an anonymous public GitHub HTTPS clone URL."
  }
}

locals {
  owner      = split(":", var.student_ceiling_arn)[4]
  name       = "student-${var.bucket_name}"
  bucket_arn = "arn:aws:s3:::${var.bucket_name}"
}

data "aws_ec2_instance_type_offerings" "zone" {
  location_type = "availability-zone"
  filter {
    name   = "location"
    values = [var.availability_zone]
  }
  filter {
    name   = "instance-type"
    values = ["t3.micro"]
  }
}

resource "aws_vpc" "lab" {
  cidr_block         = "10.40.0.0/16"
  enable_dns_support = true
}

resource "aws_subnet" "public" {
  vpc_id            = aws_vpc.lab.id
  cidr_block        = "10.40.1.0/24"
  availability_zone = var.availability_zone
}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.lab.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.lab.id
  }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

resource "terraform_data" "bucket" {
  triggers_replace = { bucket = var.bucket_name, owner = local.owner }
  provisioner "local-exec" {
    command     = "bash ./bucket.sh create"
    environment = self.triggers_replace
  }
  provisioner "local-exec" {
    when        = destroy
    command     = "bash ./bucket.sh delete"
    environment = self.triggers_replace
  }
}

resource "aws_security_group" "app" {
  vpc_id = aws_vpc.lab.id
  ingress {
    protocol    = "tcp"
    from_port   = 8080
    to_port     = 8080
    cidr_blocks = [var.access_cidrs.app]
  }
  ingress {
    protocol    = "tcp"
    from_port   = 22
    to_port     = 22
    cidr_blocks = [var.access_cidrs.ssh]
  }
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_key_pair" "lab" {
  key_name   = local.name
  public_key = trimspace(file(pathexpand(var.ssh_public_key_path)))
}

resource "aws_iam_role" "app" {
  name                 = substr(local.name, 0, 64)
  permissions_boundary = var.student_ceiling_arn
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "write" {
  name = local.name
  role = aws_iam_role.app.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "s3:PutObject"
      Resource = "${local.bucket_arn}/notes/*"
    }]
  })
}

resource "aws_iam_instance_profile" "app" {
  name = local.name
  role = aws_iam_role.app.name
}

resource "aws_instance" "app" {
  depends_on                  = [aws_route_table_association.public, terraform_data.bucket, aws_iam_role_policy.write]
  ami                         = "ami-033ea4ff4a9c726dc"
  instance_type               = "t3.micro"
  availability_zone           = var.availability_zone
  subnet_id                   = aws_subnet.public.id
  associate_public_ip_address = true
  vpc_security_group_ids      = [aws_security_group.app.id]
  key_name                    = aws_key_pair.lab.key_name
  iam_instance_profile        = aws_iam_instance_profile.app.name
  metadata_options {
    http_tokens = "required"
  }
  user_data_replace_on_change = false
  user_data = templatefile("${path.module}/bootstrap.sh.tftpl", {
    repo_url = var.repo_url
    bucket   = var.bucket_name
  })
  lifecycle {
    precondition {
      condition     = contains(data.aws_ec2_instance_type_offerings.zone.instance_types, "t3.micro")
      error_message = "Selected zone must offer t3.micro."
    }
  }
}

output "public_ip" {
  value = aws_instance.app.public_ip
}
