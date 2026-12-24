mock_provider "aws" {}

run "forensic_host_starts_stopped" {
  command = plan

  module {
    source = "../../modules/telemetry"
  }

  variables {
    account_id            = "123456789012"
    region                = "eu-west-3"
    ami_id                = "ami-00000000000000000"
    vpc_id                = "vpc-00000000000000000"
    subnet_ids            = { dmz = "subnet-00000000000000001", security = "subnet-00000000000000002", forensic = "subnet-00000000000000003" }
    lab_egress            = false
    s3_prefix_list_id     = "pl-00000000000000000"
    windows_ami_id        = null
    windows_instance_type = "m7i-flex.large"
    enable_forensic_host  = true
  }

  assert {
    condition     = aws_instance.host["forensic"].private_ip == "172.16.50.10" && !aws_instance.host["forensic"].associate_public_ip_address && aws_instance.host["forensic"].root_block_device[0].encrypted && aws_instance.host["forensic"].tags.AutoStart == "false" && aws_ec2_instance_state.forensic_initial_stop[0].state == "stopped"
    error_message = "The optional forensic node must be private, encrypted, and stopped after its initial deployment."
  }
}

run "evidence_retention_and_log_delivery" {
  command = plan

  module {
    source = "../../modules/evidence"
  }

  variables {
    account_id     = "123456789012"
    region         = "eu-west-3"
    retention_days = 1
  }

  assert {
    condition     = aws_s3_bucket.vault.object_lock_enabled && aws_s3_bucket_versioning.vault.versioning_configuration[0].status == "Enabled" && aws_s3_bucket_object_lock_configuration.vault.rule[0].default_retention[0].mode == "GOVERNANCE" && aws_s3_bucket_object_lock_configuration.vault.rule[0].default_retention[0].days == 1
    error_message = "The vault must version and retain evidence under one-day governance lock."
  }

  assert {
    condition     = alltrue([for bucket in aws_s3_bucket_public_access_block.private : bucket.block_public_acls && bucket.block_public_policy && bucket.ignore_public_acls && bucket.restrict_public_buckets]) && !aws_s3_bucket.vault.force_destroy
    error_message = "Buckets must block public access, and teardown must preserve nonempty evidence."
  }

  assert {
    condition     = one(one(aws_s3_bucket_server_side_encryption_configuration.vault.rule).apply_server_side_encryption_by_default).sse_algorithm == "aws:kms" && one(one(aws_s3_bucket_server_side_encryption_configuration.logs.rule).apply_server_side_encryption_by_default).sse_algorithm == "AES256" && !aws_s3_bucket.logs.object_lock_enabled
    error_message = "The vault needs KMS and the separate log destination must accept SSE-S3 delivery."
  }
}
