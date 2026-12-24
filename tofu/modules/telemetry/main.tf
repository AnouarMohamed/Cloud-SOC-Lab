variable "subnet_ids" { type = map(string) }
variable "vpc_id" { type = string }
variable "ami_id" { type = string }
variable "account_id" { type = string }
variable "region" { type = string }
variable "lab_egress" { type = bool }
variable "s3_prefix_list_id" { type = string }
variable "windows_ami_id" { type = string }
variable "windows_instance_type" { type = string }
variable "additional_linux_hosts" {
  type    = set(string)
  default = []
}
variable "enable_s1_http" {
  type    = bool
  default = false
}
variable "enable_phase3_nids" {
  type    = bool
  default = false
}
variable "nids_instance_type" {
  type    = string
  default = "m7i-flex.large"
}
variable "enable_forensic_host" {
  type    = bool
  default = false
}
variable "forensic_instance_type" {
  type    = string
  default = "m7i-flex.large"
}
variable "enable_k8s" {
  type    = bool
  default = false
}
variable "ssm_endpoint_sg_id" {
  type    = string
  default = null
}

locals {
  linux_networks = {
    u1 = { subnet = "users", ip = "172.16.10.11" }
    u2 = { subnet = "users", ip = "172.16.10.12" }
    s2 = { subnet = "dmz", ip = "172.16.20.11" }
    s3 = { subnet = "dmz", ip = "172.16.20.12" }
    s4 = { subnet = "dmz", ip = "172.16.20.13" }
    s5 = { subnet = "dmz", ip = "172.16.20.14" }
    s6 = { subnet = "dmz", ip = "172.16.20.15" }
  }
  linux_hosts = {
    for name in var.additional_linux_hosts : name => merge(local.linux_networks[name], {
      type = "t3.micro"
      gib  = 12
      role = "phase2_linux"
      ami  = var.ami_id
    })
  }
  windows_hosts = var.windows_ami_id == null ? {} : {
    srv-ad = { subnet = "servers", ip = "172.16.30.10" }
    u3     = { subnet = "users", ip = "172.16.10.13" }
  }
  nids_hosts = var.enable_phase3_nids ? {
    nids = { subnet = "security", ip = "172.16.40.10", type = var.nids_instance_type, gib = 30, role = "phase3_nids", ami = var.ami_id }
  } : {}
  forensic_hosts = var.enable_forensic_host ? {
    forensic = { subnet = "forensic", ip = "172.16.50.10", type = var.forensic_instance_type, gib = 30, role = "phase4_forensic", ami = var.ami_id }
  } : {}
  kubernetes_hosts = var.enable_k8s ? {
    k3s = { subnet = "dmz", ip = "172.16.20.20", type = "m7i-flex.large", gib = 24, role = "phase6_k8s", ami = var.ami_id }
  } : {}
  hosts = merge({
    siem = { subnet = "security", ip = "172.16.40.20", type = "m7i-flex.large", gib = 50, role = "pilot_siem", ami = var.ami_id }
    s1   = { subnet = "dmz", ip = "172.16.20.10", type = "t3.small", gib = 12, role = "pilot_agent", ami = var.ami_id }
    }, {
    for name, network in local.windows_hosts : name => merge(network, {
      type = var.windows_instance_type
      gib  = 40
      role = "phase2_windows"
      ami  = var.windows_ami_id
    })
  }, local.linux_hosts, local.nids_hosts, local.forensic_hosts, local.kubernetes_hosts)

  mirror_source_names = toset(concat(
    ["s1"],
    [for name, host in local.linux_hosts : name if host.subnet == "dmz"],
    keys(local.windows_hosts)
  ))

  ad_ports = {
    dns_tcp      = { protocol = "tcp", from = 53, to = 53 }
    dns_udp      = { protocol = "udp", from = 53, to = 53 }
    kerberos_tcp = { protocol = "tcp", from = 88, to = 88 }
    kerberos_udp = { protocol = "udp", from = 88, to = 88 }
    ntp          = { protocol = "udp", from = 123, to = 123 }
    rpc          = { protocol = "tcp", from = 135, to = 135 }
    ldap_tcp     = { protocol = "tcp", from = 389, to = 389 }
    ldap_udp     = { protocol = "udp", from = 389, to = 389 }
    smb          = { protocol = "tcp", from = 445, to = 445 }
    kpasswd_tcp  = { protocol = "tcp", from = 464, to = 464 }
    kpasswd_udp  = { protocol = "udp", from = 464, to = 464 }
    catalog      = { protocol = "tcp", from = 3268, to = 3268 }
    rpc_dynamic  = { protocol = "tcp", from = 49152, to = 65535 }
  }
}

resource "aws_security_group" "host" {
  for_each    = local.hosts
  name        = "secucorp-pilot-${each.key}"
  description = "Private connectivity for the ${each.key} pilot host"
  vpc_id      = var.vpc_id
}

resource "aws_vpc_security_group_ingress_rule" "telemetry" {
  for_each          = toset(["1514", "1515"])
  security_group_id = aws_security_group.host["siem"].id
  cidr_ipv4         = "${local.hosts.s1.ip}/32"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
}

resource "aws_vpc_security_group_ingress_rule" "windows_telemetry" {
  for_each = {
    for pair in setproduct(keys(local.windows_hosts), [1514, 1515]) :
    "${pair[0]}/${pair[1]}" => { host = pair[0], port = pair[1] }
  }
  security_group_id = aws_security_group.host["siem"].id
  cidr_ipv4         = "${local.windows_hosts[each.value.host].ip}/32"
  ip_protocol       = "tcp"
  from_port         = each.value.port
  to_port           = each.value.port
}

resource "aws_vpc_security_group_ingress_rule" "linux_telemetry" {
  for_each = {
    for pair in setproduct(keys(local.linux_hosts), [1514, 1515]) :
    "${pair[0]}/${pair[1]}" => { host = pair[0], port = pair[1] }
  }
  security_group_id = aws_security_group.host["siem"].id
  cidr_ipv4         = "${local.linux_hosts[each.value.host].ip}/32"
  ip_protocol       = "tcp"
  from_port         = each.value.port
  to_port           = each.value.port
}

resource "aws_vpc_security_group_ingress_rule" "linux_dmz" {
  for_each          = { for name, host in local.linux_hosts : name => host if host.subnet == "dmz" }
  security_group_id = aws_security_group.host[each.key].id
  cidr_ipv4         = "172.16.0.0/16"
  ip_protocol       = "-1"
}

resource "aws_vpc_security_group_ingress_rule" "domain_client" {
  for_each          = var.windows_ami_id == null ? {} : local.ad_ports
  security_group_id = aws_security_group.host["srv-ad"].id
  cidr_ipv4         = "${local.windows_hosts.u3.ip}/32"
  ip_protocol       = each.value.protocol
  from_port         = each.value.from
  to_port           = each.value.to
}

resource "aws_vpc_security_group_ingress_rule" "dmz_icmp" {
  security_group_id = aws_security_group.host["s1"].id
  cidr_ipv4         = "172.16.0.0/16"
  ip_protocol       = "icmp"
  from_port         = 8
  to_port           = -1
}

resource "aws_vpc_security_group_ingress_rule" "s1_http" {
  count             = var.enable_s1_http ? 1 : 0
  security_group_id = aws_security_group.host["s1"].id
  cidr_ipv4         = "172.16.0.0/16"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_egress_rule" "lab" {
  for_each          = { for name, host in local.hosts : name => host if name != "k3s" }
  security_group_id = aws_security_group.host[each.key].id
  cidr_ipv4         = "172.16.0.0/16"
  ip_protocol       = "-1"
}

resource "aws_vpc_security_group_egress_rule" "s3" {
  for_each          = local.hosts
  security_group_id = aws_security_group.host[each.key].id
  prefix_list_id    = var.s3_prefix_list_id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_vpc_security_group_egress_rule" "temporary_install" {
  for_each = var.lab_egress ? {
    for pair in setproduct([for name in keys(local.hosts) : name if name != "k3s"], ["80", "443"]) :
    join("/", pair) => { host = pair[0], port = tonumber(pair[1]) }
  } : {}
  security_group_id = aws_security_group.host[each.value.host].id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = each.value.port
  to_port           = each.value.port
}

resource "aws_iam_role" "ssm" {
  name = "secucorp-pilot-nodes"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "ssm" {
  role = aws_iam_role.ssm.id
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

resource "aws_iam_instance_profile" "ssm" {
  name = "secucorp-pilot-nodes"
  role = aws_iam_role.ssm.name
}

resource "aws_instance" "host" {
  for_each                    = local.hosts
  ami                         = each.value.ami
  instance_type               = each.value.type
  subnet_id                   = var.subnet_ids[each.value.subnet]
  private_ip                  = each.value.ip
  associate_public_ip_address = false
  vpc_security_group_ids      = [aws_security_group.host[each.key].id]
  iam_instance_profile        = aws_iam_instance_profile.ssm.name

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    encrypted   = true
    volume_type = "gp3"
    volume_size = each.value.gib
  }
  dynamic "credit_specification" {
    for_each = startswith(each.value.type, "t3.") ? [1] : []
    content {
      cpu_credits = "standard"
    }
  }
  tags = {
    Name            = each.key
    AutoStart       = contains(["forensic", "k3s"], each.key) ? "false" : "true"
    SecuCorpAnsible = each.value.role
  }
  depends_on = [aws_iam_role_policy.ssm]
}

resource "aws_ec2_instance_state" "forensic_initial_stop" {
  count       = var.enable_forensic_host ? 1 : 0
  instance_id = aws_instance.host["forensic"].id
  state       = "stopped"
  lifecycle {
    ignore_changes = [state]
  }
}

resource "aws_s3_bucket" "transfer" {
  bucket = "secucorp-transfer-${var.account_id}-${var.region}"
}

resource "aws_s3_bucket_public_access_block" "transfer" {
  bucket                  = aws_s3_bucket.transfer.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "transfer" {
  bucket = aws_s3_bucket.transfer.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "transfer" {
  bucket = aws_s3_bucket.transfer.id
  rule {
    id     = "expire-staging"
    status = "Enabled"
    filter {}
    expiration {
      days = 1
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

resource "aws_s3_bucket_policy" "transfer" {
  bucket = aws_s3_bucket.transfer.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Deny"
      Action    = "s3:*"
      Principal = "*"
      Resource  = [aws_s3_bucket.transfer.arn, "${aws_s3_bucket.transfer.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

output "instance_ids" { value = [for host in aws_instance.host : host.id] }
output "transfer_bucket" { value = aws_s3_bucket.transfer.id }
output "nids_eni_id" { value = try(aws_instance.host["nids"].primary_network_interface_id, null) }
output "mirror_source_eni_ids" {
  value = { for name in local.mirror_source_names : name => aws_instance.host[name].primary_network_interface_id }
}

resource "aws_vpc_security_group_ingress_rule" "nids_vxlan" {
  count             = var.enable_phase3_nids ? 1 : 0
  security_group_id = aws_security_group.host["nids"].id
  cidr_ipv4         = "172.16.0.0/16"
  ip_protocol       = "udp"
  from_port         = 4789
  to_port           = 4789
}

resource "aws_vpc_security_group_ingress_rule" "nids_telemetry" {
  for_each          = var.enable_phase3_nids ? toset(["1514", "1515"]) : toset([])
  security_group_id = aws_security_group.host["siem"].id
  cidr_ipv4         = "${local.nids_hosts.nids.ip}/32"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
}
