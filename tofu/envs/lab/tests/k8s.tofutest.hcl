mock_provider "aws" {}

run "private_kubernetes_node" {
  command = plan

  module {
    source = "../../modules/telemetry"
  }

  variables {
    subnet_ids            = { dmz = "subnet-0123456789abcdef0", security = "subnet-0123456789abcdef1" }
    vpc_id                = "vpc-0123456789abcdef0"
    ami_id                = "ami-0123456789abcdef0"
    account_id            = "123456789012"
    region                = "eu-west-3"
    lab_egress            = false
    s3_prefix_list_id     = "pl-0123456789abcdef0"
    windows_ami_id        = null
    windows_instance_type = "m7i-flex.large"
    ssm_endpoint_sg_id    = "sg-0123456789abcdef0"
    enable_k8s            = true
  }

  assert {
    condition = (
      aws_instance.host["k3s"].private_ip == "172.16.20.20" &&
      aws_instance.host["k3s"].instance_type == "m7i-flex.large" &&
      !aws_instance.host["k3s"].associate_public_ip_address &&
      aws_instance.host["k3s"].root_block_device[0].encrypted &&
      aws_instance.host["k3s"].metadata_options[0].http_tokens == "required" &&
      aws_instance.host["k3s"].metadata_options[0].http_put_response_hop_limit == 1 &&
      aws_instance.host["k3s"].tags.AutoStart == "false"
    )
    error_message = "Kubernetes requires a private encrypted instance with IMDSv2 and no automatic session start."
  }

  assert {
    condition = (
      !contains(keys(aws_vpc_security_group_egress_rule.lab), "k3s") &&
      !contains(keys(aws_vpc_security_group_egress_rule.temporary_install), "k3s/443") &&
      aws_vpc_security_group_egress_rule.k8s_ssm["k3s"].referenced_security_group_id == var.ssm_endpoint_sg_id &&
      aws_vpc_security_group_egress_rule.s3["k3s"].prefix_list_id == var.s3_prefix_list_id &&
      aws_vpc_security_group_egress_rule.k8s_wazuh["k3s"].cidr_ipv4 == "172.16.40.20/32" &&
      aws_vpc_security_group_ingress_rule.k8s_wazuh["k3s"].cidr_ipv4 == "172.16.20.20/32" &&
      !contains(keys(output.mirror_source_eni_ids), "k3s")
    )
    error_message = "The first Kubernetes stage requires only the private SSM, S3 and Wazuh paths and no new mirror source."
  }
}
