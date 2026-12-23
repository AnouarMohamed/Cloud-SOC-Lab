mock_provider "aws" {}

run "private_routing" {
  command = plan

  module {
    source = "../../modules/network"
  }

  variables {
    region     = "eu-west-3"
    az         = "eu-west-3a"
    lab_egress = false
  }

  assert {
    condition     = length(aws_route.cross_subnet) == 30 && aws_route.cross_subnet["users/dmz"].destination_cidr_block == "172.16.20.0/24" && aws_route.cross_subnet["dmz/users"].destination_cidr_block == "172.16.10.0/24"
    error_message = "Every private subnet pair must have routes in both directions."
  }

  assert {
    condition     = length(aws_route.install_egress) == 0 && length(aws_eip.firewall) == 0 && length(aws_vpc_security_group_egress_rule.firewall_internet) == 0
    error_message = "Egress-off mode must have no private default routes, firewall EIP or public egress rules."
  }

  assert {
    condition     = length(local.s3_subnets) == 6 && !contains(local.s3_subnets, "fake-internet") && aws_network_interface.firewall.source_dest_check == false
    error_message = "S3 must omit the fake-internet route table, and the firewall ENI must permit forwarding."
  }
}

run "temporary_egress_excludes_attacker" {
  command = plan

  module {
    source = "../../modules/network"
  }

  variables {
    region     = "eu-west-3"
    az         = "eu-west-3a"
    lab_egress = true
  }

  assert {
    condition     = length(aws_route.install_egress) == 5 && !contains(keys(aws_route.install_egress), "fake-internet") && length(aws_eip.firewall) == 1
    error_message = "Temporary install egress must omit the attacker subnet."
  }
}
