mock_provider "aws" {
  mock_data "aws_ami" {
    defaults = {
      id = "ami-04d8983ffbc0a7d1b"
    }
  }
  mock_resource "aws_iam_role" {
    defaults = {
      arn = "arn:aws:iam::227755136916:role/secucorp-nightly-stop"
    }
  }
}

run "phase3_nids_and_mirroring" {
  command = plan

  variables {
    account_id               = "227755136916"
    az                       = "eu-west-3a"
    encryption_key_arn       = "arn:aws:kms:eu-west-3:227755136916:key/11111111-2222-3333-4444-555555555555"
    firewall_ami_id          = "ami-04d8983ffbc0a7d1b"
    windows_ami_id           = "ami-0a3a406f4b4e292f6"
    windows_instance_type    = "m7i-flex.large"
    enable_telemetry_pilot   = true
    additional_linux_hosts   = ["u1", "u2", "s2"]
    enable_s1_http           = true
    enable_phase3_nids       = true
    nids_instance_type       = "m7i-flex.large"
    enable_traffic_mirroring = true
    budget_email             = "alerts@example.invalid"
  }

  assert {
    condition     = toset(keys(module.telemetry[0].mirror_source_eni_ids)) == toset(["s1", "s2", "srv-ad", "u3"])
    error_message = "Mirroring must target s1, s2, srv-ad, and u3."
  }

  assert {
    condition     = length(module.mirroring[0].mirror_session_ids) == 4
    error_message = "Mirroring must create 4 traffic mirror sessions."
  }
}
