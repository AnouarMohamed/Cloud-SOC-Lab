variable "u3_containment_instance_id" {
  type    = string
  default = null
}

data "aws_instances" "active_users" {
  count                = var.u3_containment_instance_id == null ? 0 : 1
  instance_state_names = ["pending", "running", "stopping", "shutting-down"]

  filter {
    name   = "subnet-id"
    values = [aws_subnet.lab["users"].id]
  }
}

data "aws_instance" "containment_target" {
  count       = var.u3_containment_instance_id == null ? 0 : 1
  instance_id = var.u3_containment_instance_id
}

data "aws_network_interface" "containment_ssm" {
  for_each = var.u3_containment_instance_id == null ? toset([]) : toset(["ssm", "ssmmessages"])
  id       = one(aws_vpc_endpoint.ssm[each.key].network_interface_ids)
}

locals {
  containment_permissions = merge({
    for name, endpoint in data.aws_network_interface.containment_ssm : name => {
      number   = name == "ssm" ? 100 : 110
      cidr     = "${endpoint.private_ip}/32"
      protocol = "tcp"
      port     = 443
    }
    }, {
    ad_dns_tcp = { number = 120, cidr = "172.16.30.10/32", protocol = "tcp", port = 53 }
    ad_dns_udp = { number = 130, cidr = "172.16.30.10/32", protocol = "udp", port = 53 }
  })
}

resource "aws_network_acl" "u3_containment" {
  count  = var.u3_containment_instance_id == null ? 0 : 1
  vpc_id = aws_vpc.lab.id
  tags   = { Name = "secucorp-u3-containment" }

  dynamic "egress" {
    for_each = local.containment_permissions
    content {
      rule_no    = egress.value.number
      action     = "allow"
      cidr_block = egress.value.cidr
      protocol   = egress.value.protocol
      from_port  = egress.value.port
      to_port    = egress.value.port
    }
  }

  dynamic "ingress" {
    for_each = local.containment_permissions
    content {
      rule_no    = ingress.value.number
      action     = "allow"
      cidr_block = ingress.value.cidr
      protocol   = ingress.value.protocol
      from_port  = 49152
      to_port    = 65535
    }
  }

  lifecycle {
    precondition {
      condition     = !var.lab_egress && toset(data.aws_instances.active_users[0].ids) == toset([var.u3_containment_instance_id])
      error_message = "Containment requires egress off and u3 as the only active instance in the users subnet."
    }
    precondition {
      condition = (
        lookup(data.aws_instance.containment_target[0].tags, "Name", "") == "u3" &&
        data.aws_instance.containment_target[0].private_ip == "172.16.10.13" &&
        contains([null, ""], data.aws_instance.containment_target[0].public_ip)
      )
      error_message = "The supplied instance must be the private u3 workstation."
    }
  }
}

resource "aws_network_acl_association" "u3_containment" {
  count          = var.u3_containment_instance_id == null ? 0 : 1
  network_acl_id = aws_network_acl.u3_containment[0].id
  subnet_id      = aws_subnet.lab["users"].id
}
