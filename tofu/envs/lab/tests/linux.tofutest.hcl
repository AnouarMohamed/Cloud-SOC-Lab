mock_provider "aws" {}

run "staged_linux_hosts" {
  command = plan

  module {
    source = "../../modules/telemetry"
  }

  variables {
    subnet_ids = {
      dmz      = "subnet-00000000000000001"
      security = "subnet-00000000000000002"
      users    = "subnet-00000000000000003"
    }
    account_id             = "123456789012"
    region                 = "eu-west-3"
    vpc_id                 = "vpc-00000000000000001"
    s3_prefix_list_id      = "pl-00000000000000001"
    ami_id                 = "ami-00000000000000001"
    windows_ami_id         = null
    windows_instance_type  = "t3.medium"
    lab_egress             = false
    additional_linux_hosts = ["u1", "u2", "s2"]
  }

  assert {
    condition = alltrue([
      for name, address in { u1 = "172.16.10.11", u2 = "172.16.10.12", s2 = "172.16.20.11" } :
      aws_instance.host[name].private_ip == address &&
      aws_instance.host[name].instance_type == "t3.micro" &&
      aws_instance.host[name].associate_public_ip_address == false &&
      aws_instance.host[name].metadata_options[0].http_tokens == "required" &&
      aws_instance.host[name].root_block_device[0].encrypted
    ])
    error_message = "The selected Linux hosts must use the expected private addresses, t3.micro, IMDSv2, and encrypted disks."
  }

  assert {
    condition = (
      toset(keys(aws_vpc_security_group_ingress_rule.linux_dmz)) == toset(["s2"]) &&
      aws_vpc_security_group_ingress_rule.linux_dmz["s2"].cidr_ipv4 == "172.16.0.0/16" &&
      length(aws_vpc_security_group_ingress_rule.linux_telemetry) == 6 &&
      length(aws_vpc_security_group_egress_rule.temporary_install) == 0
    )
    error_message = "Only the selected DMZ host should admit lab traffic, with agent rules for all three hosts and no internet install egress."
  }
}
