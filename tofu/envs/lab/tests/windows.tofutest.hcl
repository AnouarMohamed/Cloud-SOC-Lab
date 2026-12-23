mock_provider "aws" {}

run "private_windows_hosts" {
  command = plan

  module {
    source = "../../modules/telemetry"
  }

  variables {
    subnet_ids = {
      dmz      = "subnet-00000000000000001"
      security = "subnet-00000000000000002"
      servers  = "subnet-00000000000000003"
      users    = "subnet-00000000000000004"
    }
    vpc_id                = "vpc-00000000000000001"
    s3_prefix_list_id     = "pl-00000000000000001"
    account_id            = "123456789012"
    region                = "eu-west-3"
    ami_id                = "ami-00000000000000001"
    windows_ami_id        = "ami-00000000000000002"
    windows_instance_type = "m7i-flex.large"
    lab_egress            = false
  }

  assert {
    condition = alltrue([
      for name in ["srv-ad", "u3"] :
      aws_instance.host[name].ami == var.windows_ami_id &&
      aws_instance.host[name].associate_public_ip_address == false &&
      aws_instance.host[name].metadata_options[0].http_tokens == "required" &&
      aws_instance.host[name].root_block_device[0].encrypted
    ])
    error_message = "Both Windows hosts must use the pinned Windows AMI, encrypted EBS, IMDSv2 and private addressing."
  }

  assert {
    condition = (
      aws_instance.host["srv-ad"].private_ip == "172.16.30.10" &&
      aws_instance.host["u3"].private_ip == "172.16.10.13" &&
      length(aws_vpc_security_group_egress_rule.temporary_install) == 0 &&
      alltrue([for rule in aws_vpc_security_group_ingress_rule.domain_client : rule.cidr_ipv4 == "172.16.10.13/32"]) &&
      length(aws_vpc_security_group_ingress_rule.windows_telemetry) == 4
    )
    error_message = "The Windows hosts must have the reserved private addresses, scoped domain and telemetry rules, and no install egress."
  }
}
