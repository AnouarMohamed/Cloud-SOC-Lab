variable "firewall_eni_id" { type = string }
variable "firewall_ami_id" { type = string }
variable "lab_egress" { type = bool }
variable "firewall_instance_type" { type = string }
variable "firewall_eip_allocation_id" { type = string }

resource "aws_iam_role" "firewall" {
  name = "secucorp-firewall"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "firewall_ssm" {
  role = aws_iam_role.firewall.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "ssm:UpdateInstanceInformation",
        "ssmmessages:CreateControlChannel",
        "ssmmessages:CreateDataChannel",
        "ssmmessages:OpenControlChannel",
        "ssmmessages:OpenDataChannel",
      ]
      Resource = "*"
    }]
  })
}

resource "aws_iam_instance_profile" "firewall" {
  name = "secucorp-firewall"
  role = aws_iam_role.firewall.name
}

resource "aws_instance" "firewall" {
  ami                         = var.firewall_ami_id
  instance_type               = var.firewall_instance_type
  iam_instance_profile        = aws_iam_instance_profile.firewall.name
  user_data_replace_on_change = true
  user_data = templatefile("${path.module}/firewall.sh.tftpl", {
    lab_egress = var.lab_egress
  })
  primary_network_interface {
    network_interface_id = var.firewall_eni_id
  }
  metadata_options {
    http_tokens                 = "required"
    http_endpoint               = "enabled"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    encrypted   = true
    volume_type = "gp3"
    volume_size = 20
  }
  credit_specification {
    cpu_credits = "standard"
  }
  tags       = { Name = "fw-nips", AutoStart = "true" }
  depends_on = [aws_iam_role_policy.firewall_ssm]

  lifecycle {
    # The managed ENI owns this setting. The instance default would re-enable it.
    ignore_changes = [source_dest_check]
  }
}

output "instance_id" { value = aws_instance.firewall.id }

resource "aws_eip_association" "install_egress" {
  count         = var.lab_egress ? 1 : 0
  allocation_id = var.firewall_eip_allocation_id
  instance_id   = aws_instance.firewall.id
}
