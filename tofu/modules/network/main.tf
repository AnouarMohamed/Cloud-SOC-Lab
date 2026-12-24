variable "region" { type = string }
variable "az" { type = string }
variable "lab_egress" { type = bool }
variable "enable_firewall_staging" {
  type    = bool
  default = false
}

locals {
  subnets = {
    edge            = "172.16.0.0/24"
    users           = "172.16.10.0/24"
    dmz             = "172.16.20.0/24"
    servers         = "172.16.30.0/24"
    security        = "172.16.40.0/24"
    forensic        = "172.16.50.0/24"
    "fake-internet" = "172.16.66.0/24"
  }
  private    = { for name, cidr in local.subnets : name => cidr if name != "edge" }
  s3_subnets = [for name in keys(local.subnets) : name if name != "fake-internet"]
  pairs = {
    for pair in setproduct(keys(local.private), keys(local.private)) :
    join("/", pair) => { source = pair[0], dest = pair[1] } if pair[0] != pair[1]
  }
}

resource "aws_vpc" "lab" {
  cidr_block           = "172.16.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = { Name = "secucorp" }
}

resource "aws_subnet" "lab" {
  for_each                = local.subnets
  vpc_id                  = aws_vpc.lab.id
  availability_zone       = var.az
  cidr_block              = each.value
  map_public_ip_on_launch = false
  tags                    = { Name = "secucorp-${each.key}" }
}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
}

resource "aws_route_table" "lab" {
  for_each = local.subnets
  vpc_id   = aws_vpc.lab.id
  tags     = { Name = "secucorp-${each.key}" }
}

resource "aws_route_table_association" "lab" {
  for_each       = local.subnets
  subnet_id      = aws_subnet.lab[each.key].id
  route_table_id = aws_route_table.lab[each.key].id
}

resource "aws_security_group" "firewall" {
  name        = "secucorp-firewall"
  description = "Middlebox ingress from lab only"
  vpc_id      = aws_vpc.lab.id
}

resource "aws_vpc_security_group_ingress_rule" "firewall_lab" {
  security_group_id = aws_security_group.firewall.id
  ip_protocol       = "-1"
  cidr_ipv4         = aws_vpc.lab.cidr_block
}

resource "aws_vpc_security_group_egress_rule" "firewall_lab" {
  security_group_id = aws_security_group.firewall.id
  ip_protocol       = "-1"
  cidr_ipv4         = aws_vpc.lab.cidr_block
}

resource "aws_vpc_security_group_egress_rule" "firewall_internet" {
  for_each          = var.lab_egress ? toset(["80", "443"]) : toset([])
  security_group_id = aws_security_group.firewall.id
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
  cidr_ipv4         = "0.0.0.0/0"
}

resource "aws_network_interface" "firewall" {
  subnet_id         = aws_subnet.lab["edge"].id
  private_ips       = ["172.16.0.10"]
  security_groups   = [aws_security_group.firewall.id]
  source_dest_check = false
  tags              = { Name = "fw-nips" }
}

resource "aws_route" "cross_subnet" {
  for_each               = local.pairs
  route_table_id         = aws_route_table.lab[each.value.source].id
  destination_cidr_block = local.subnets[each.value.dest]
  network_interface_id   = aws_network_interface.firewall.id
}

resource "aws_route" "edge_internet" {
  route_table_id         = aws_route_table.lab["edge"].id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.lab.id
}

resource "aws_route" "install_egress" {
  for_each               = var.lab_egress ? { for k, v in local.private : k => v if k != "fake-internet" } : {}
  route_table_id         = aws_route_table.lab[each.key].id
  destination_cidr_block = "0.0.0.0/0"
  network_interface_id   = aws_network_interface.firewall.id
}

resource "aws_eip" "firewall" {
  count      = var.lab_egress ? 1 : 0
  domain     = "vpc"
  depends_on = [aws_internet_gateway.lab, aws_route.edge_internet]
}

resource "aws_security_group" "endpoint" {
  name        = "secucorp-ssm-endpoints"
  description = "HTTPS from lab nodes"
  vpc_id      = aws_vpc.lab.id
}

resource "aws_vpc_security_group_ingress_rule" "endpoint" {
  security_group_id = aws_security_group.endpoint.id
  cidr_ipv4         = aws_vpc.lab.cidr_block
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_vpc_endpoint" "ssm" {
  for_each            = toset(["ssm", "ssmmessages"])
  vpc_id              = aws_vpc.lab.id
  service_name        = "com.amazonaws.${var.region}.${each.key}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = [aws_subnet.lab["edge"].id]
  security_group_ids  = [aws_security_group.endpoint.id]
  private_dns_enabled = true
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.lab.id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [for name in local.s3_subnets : aws_route_table.lab[name].id]
}

resource "aws_vpc_security_group_egress_rule" "firewall_s3" {
  count             = var.enable_firewall_staging ? 1 : 0
  security_group_id = aws_security_group.firewall.id
  prefix_list_id    = aws_vpc_endpoint.s3.prefix_list_id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

output "firewall_eni_id" { value = aws_network_interface.firewall.id }
output "vpc_id" { value = aws_vpc.lab.id }
output "subnet_ids" { value = { for name, subnet in aws_subnet.lab : name => subnet.id } }
output "s3_prefix_list_id" { value = aws_vpc_endpoint.s3.prefix_list_id }
output "ssm_endpoint_sg_id" { value = aws_security_group.endpoint.id }
output "firewall_eip_allocation_id" { value = one(aws_eip.firewall[*].id) }
