resource "aws_vpc_security_group_egress_rule" "k8s_ssm" {
  for_each                     = local.kubernetes_hosts
  security_group_id            = aws_security_group.host[each.key].id
  referenced_security_group_id = var.ssm_endpoint_sg_id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
}

resource "aws_vpc_security_group_egress_rule" "k8s_wazuh" {
  for_each          = local.kubernetes_hosts
  security_group_id = aws_security_group.host[each.key].id
  cidr_ipv4         = "${local.hosts.siem.ip}/32"
  ip_protocol       = "tcp"
  from_port         = 1514
  to_port           = 1515
}

resource "aws_vpc_security_group_ingress_rule" "k8s_wazuh" {
  for_each          = local.kubernetes_hosts
  security_group_id = aws_security_group.host["siem"].id
  cidr_ipv4         = "${each.value.ip}/32"
  ip_protocol       = "tcp"
  from_port         = 1514
  to_port           = 1515
}
