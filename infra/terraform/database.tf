resource "aws_security_group" "db" {
  name        = "${var.name}-db"
  description = "Only the service tasks may reach PostgreSQL"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.service.id]
  }
}

resource "aws_db_subnet_group" "this" {
  name       = var.name
  subnet_ids = data.aws_subnets.default.ids
}

resource "aws_db_instance" "this" {
  identifier             = var.name
  engine                 = "postgres"
  engine_version         = "16"
  instance_class         = var.db_instance_class
  allocated_storage      = 20
  storage_encrypted      = true
  db_name                = "notes"
  username               = "app"
  db_subnet_group_name   = aws_db_subnet_group.this.name
  vpc_security_group_ids = [aws_security_group.db.id]
  publicly_accessible    = false

  # RDS generates the password and keeps it in Secrets Manager; it never appears here.
  manage_master_user_password = true

  backup_retention_period = 7
  skip_final_snapshot     = true # demo stack: destroy leaves nothing behind
}
