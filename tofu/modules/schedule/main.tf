variable "instance_ids" { type = list(string) }
variable "account_id" { type = string }
variable "region" { type = string }
variable "timezone" { type = string }
variable "stop_cron" { type = string }

resource "aws_scheduler_schedule_group" "lab" {
  name = "secucorp"
}

resource "aws_iam_role" "stop" {
  name = "secucorp-nightly-stop"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "scheduler.amazonaws.com" }
      Condition = {
        StringEquals = { "aws:SourceAccount" = var.account_id }
        ArnEquals    = { "aws:SourceArn" = aws_scheduler_schedule_group.lab.arn }
      }
    }]
  })
}

resource "aws_iam_role_policy" "stop" {
  role = aws_iam_role.stop.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "ec2:StopInstances"
      Resource = [for id in var.instance_ids : "arn:aws:ec2:${var.region}:${var.account_id}:instance/${id}"]
    }]
  })
}

resource "aws_scheduler_schedule" "stop" {
  name                         = "nightly-stop"
  group_name                   = aws_scheduler_schedule_group.lab.name
  schedule_expression          = var.stop_cron
  schedule_expression_timezone = var.timezone
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:stopInstances"
    role_arn = aws_iam_role.stop.arn
    input    = jsonencode({ InstanceIds = var.instance_ids })
  }
  depends_on = [aws_iam_role_policy.stop]
}
