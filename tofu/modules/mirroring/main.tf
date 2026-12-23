variable "target_eni_id" {
  type        = string
  description = "Primary ENI ID of the nids host receiving VXLAN mirrored traffic."
}

variable "source_eni_ids" {
  type        = map(string)
  description = "Map of host name to source ENI ID for Traffic Mirroring sessions."
}

locals {
  ordered_sources = sort(keys(var.source_eni_ids))
  source_vnis = {
    for idx, name in local.ordered_sources : name => 10001 + idx
  }
}

resource "aws_ec2_traffic_mirror_target" "nids" {
  description          = "SecuCorp NIDS VXLAN mirror target"
  network_interface_id = var.target_eni_id
  tags = {
    Name = "secucorp-nids-target"
  }
}

resource "aws_ec2_traffic_mirror_filter" "lab" {
  description = "Capture internal SecuCorp VPC lab traffic"
  tags = {
    Name = "secucorp-lab-mirror-filter"
  }
}

resource "aws_ec2_traffic_mirror_filter_rule" "ingress" {
  traffic_mirror_filter_id = aws_ec2_traffic_mirror_filter.lab.id
  rule_number              = 100
  rule_action              = "accept"
  traffic_direction        = "ingress"
  protocol                 = 0
  source_cidr_block        = "172.16.0.0/16"
  destination_cidr_block   = "172.16.0.0/16"
}

resource "aws_ec2_traffic_mirror_filter_rule" "egress" {
  traffic_mirror_filter_id = aws_ec2_traffic_mirror_filter.lab.id
  rule_number              = 100
  rule_action              = "accept"
  traffic_direction        = "egress"
  protocol                 = 0
  source_cidr_block        = "172.16.0.0/16"
  destination_cidr_block   = "172.16.0.0/16"
}

resource "aws_ec2_traffic_mirror_session" "source" {
  for_each                 = var.source_eni_ids
  description              = "SecuCorp mirror session for ${each.key}"
  network_interface_id     = each.value
  traffic_mirror_filter_id = aws_ec2_traffic_mirror_filter.lab.id
  traffic_mirror_target_id = aws_ec2_traffic_mirror_target.nids.id
  session_number           = 1
  virtual_network_id       = local.source_vnis[each.key]
  tags = {
    Name = "secucorp-mirror-${each.key}"
  }
}

output "mirror_target_id" { value = aws_ec2_traffic_mirror_target.nids.id }
output "mirror_session_ids" { value = { for k, s in aws_ec2_traffic_mirror_session.source : k => s.id } }
