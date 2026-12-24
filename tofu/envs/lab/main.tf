terraform {
  required_version = "= 1.13.13"
  backend "s3" {
    use_lockfile = true
    encrypt      = true
  }
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
  encryption {
    key_provider "aws_kms" "lab" {
      kms_key_id = var.encryption_key_arn
      region     = var.region
      key_spec   = "AES_256"
    }
    method "aes_gcm" "lab" {
      keys = key_provider.aws_kms.lab
    }
    state {
      method   = method.aes_gcm.lab
      enforced = true
    }
    plan {
      method   = method.aes_gcm.lab
      enforced = true
    }
  }
}

variable "region" {
  type    = string
  default = "eu-west-3"
}
variable "account_id" {
  type = string
}
variable "encryption_key_arn" {
  type = string
}

provider "aws" {
  region              = var.region
  allowed_account_ids = [var.account_id]
  default_tags {
    tags = { Project = "SecuCorpCloudSOC" }
  }
}

variable "az" { type = string }
variable "firewall_ami_id" {
  type = string
  validation {
    condition     = can(regex("^ami-[0-9a-f]{17}$", var.firewall_ami_id))
    error_message = "Supply a reviewed regional AMI ID from the Canonical SSM parameter."
  }
}
variable "lab_egress" {
  type    = bool
  default = false
}

variable "u3_containment_instance_id" {
  description = "Instance ID from a separate owner-approved u3 containment decision."
  type        = string
  default     = null

  validation {
    condition     = var.u3_containment_instance_id == null || can(regex("^i-[0-9a-f]{17}$", var.u3_containment_instance_id))
    error_message = "Supply a valid EC2 instance ID or leave containment disabled."
  }
}
variable "firewall_instance_type" {
  type    = string
  default = "t3.medium"
  validation {
    condition     = contains(["t3.small", "t3.medium"], var.firewall_instance_type)
    error_message = "Choose t3.medium or the Free Tier eligible t3.small."
  }
}
variable "enable_telemetry_pilot" {
  type    = bool
  default = false
}
variable "additional_linux_hosts" {
  type        = set(string)
  default     = []
  description = "Additional Phase 2 Linux hosts to include in the lab rollout."
  validation {
    condition     = alltrue([for host in var.additional_linux_hosts : contains(["u1", "u2", "s2", "s3", "s4", "s5", "s6"], host)])
    error_message = "Additional Linux hosts must be selected from u1, u2, and s2 through s6."
  }
  validation {
    condition     = length(var.additional_linux_hosts) == 0 || var.enable_telemetry_pilot
    error_message = "Additional Linux hosts require enable_telemetry_pilot."
  }
}
variable "enable_s1_http" {
  type        = bool
  default     = false
  description = "Allow private IPv4 HTTP traffic to the s1 web host."
  validation {
    condition     = !var.enable_s1_http || var.enable_telemetry_pilot
    error_message = "Private s1 HTTP requires enable_telemetry_pilot."
  }
}
variable "enable_phase3_nids" {
  type        = bool
  default     = false
  description = "Deploy the Phase 3 NIDS sensor host (Suricata/Zeek)."
  validation {
    condition     = !var.enable_phase3_nids || var.enable_telemetry_pilot
    error_message = "Phase 3 NIDS requires enable_telemetry_pilot."
  }
}
variable "nids_instance_type" {
  type    = string
  default = "m7i-flex.large"
  validation {
    condition     = contains(["t3.large", "m7i-flex.large"], var.nids_instance_type)
    error_message = "Choose t3.large or the Free plan eligible m7i-flex.large."
  }
}
variable "enable_traffic_mirroring" {
  type        = bool
  default     = false
  description = "Attach AWS VPC Traffic Mirroring sessions to the NIDS sensor."
  validation {
    condition     = !var.enable_traffic_mirroring || var.enable_phase3_nids
    error_message = "Traffic Mirroring requires enable_phase3_nids."
  }
}
variable "windows_ami_id" {
  type        = string
  default     = null
  description = "Reviewed Windows Server 2022 AMI from the regional AWS public SSM parameter. Null omits both Windows hosts."
  validation {
    condition     = var.windows_ami_id == null || can(regex("^ami-[0-9a-f]{17}$", var.windows_ami_id))
    error_message = "Supply a reviewed Windows Server 2022 AMI ID or leave it null."
  }
  validation {
    condition     = var.windows_ami_id == null || var.enable_telemetry_pilot
    error_message = "The Windows hosts require enable_telemetry_pilot."
  }
}
variable "windows_instance_type" {
  type    = string
  default = "t3.medium"
  validation {
    condition     = contains(["t3.medium", "m7i-flex.large"], var.windows_instance_type)
    error_message = "Choose the specified t3.medium or the Free plan eligible m7i-flex.large."
  }
}
variable "budget_usd" {
  type    = number
  default = 50
  validation {
    condition     = var.budget_usd > 0
    error_message = "The monthly budget must be positive."
  }
}
variable "budget_email" {
  type      = string
  sensitive = true
}
variable "stop_timezone" {
  type    = string
  default = "Africa/Casablanca"
}
variable "stop_cron" {
  type    = string
  default = "cron(0 22 * * ? *)"
}

data "aws_ami" "firewall" {
  owners = ["099720109477"]
  filter {
    name   = "image-id"
    values = [var.firewall_ami_id]
  }
  filter {
    name   = "architecture"
    values = ["x86_64"]
  }
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

data "aws_ami" "windows" {
  count  = var.windows_ami_id == null ? 0 : 1
  owners = ["amazon"]

  filter {
    name   = "image-id"
    values = [var.windows_ami_id]
  }
  filter {
    name   = "name"
    values = ["Windows_Server-2022-English-Full-Base-*"]
  }
  filter {
    name   = "architecture"
    values = ["x86_64"]
  }
}

module "network" {
  enable_firewall_staging    = var.enable_phase3_nids
  source                     = "../../modules/network"
  region                     = var.region
  az                         = var.az
  lab_egress                 = var.lab_egress
  u3_containment_instance_id = var.u3_containment_instance_id
}

module "compute" {
  source                     = "../../modules/compute"
  firewall_eni_id            = module.network.firewall_eni_id
  firewall_ami_id            = data.aws_ami.firewall.id
  firewall_instance_type     = var.firewall_instance_type
  firewall_eip_allocation_id = module.network.firewall_eip_allocation_id
  lab_egress                 = var.lab_egress
}

module "schedule" {
  source       = "../../modules/schedule"
  instance_ids = concat([module.compute.instance_id], flatten(module.telemetry[*].instance_ids))
  account_id   = var.account_id
  region       = var.region
  timezone     = var.stop_timezone
  stop_cron    = var.stop_cron
}

module "telemetry" {
  count                  = var.enable_telemetry_pilot ? 1 : 0
  source                 = "../../modules/telemetry"
  ami_id                 = data.aws_ami.firewall.id
  subnet_ids             = module.network.subnet_ids
  vpc_id                 = module.network.vpc_id
  s3_prefix_list_id      = module.network.s3_prefix_list_id
  account_id             = var.account_id
  region                 = var.region
  lab_egress             = var.lab_egress
  windows_ami_id         = one(data.aws_ami.windows[*].id)
  windows_instance_type  = var.windows_instance_type
  additional_linux_hosts = var.additional_linux_hosts
  enable_s1_http         = var.enable_s1_http
  enable_phase3_nids     = var.enable_phase3_nids
  nids_instance_type     = var.nids_instance_type
  enable_forensic_host   = var.enable_forensic_host
  forensic_instance_type = var.forensic_instance_type
  enable_k8s             = var.enable_k8s
  ssm_endpoint_sg_id     = module.network.ssm_endpoint_sg_id
}

module "mirroring" {
  count          = var.enable_traffic_mirroring ? 1 : 0
  source         = "../../modules/mirroring"
  target_eni_id  = module.telemetry[0].nids_eni_id
  source_eni_ids = module.telemetry[0].mirror_source_eni_ids
}

variable "enable_evidence_vault" {
  type    = bool
  default = false
}

variable "enable_k8s" {
  description = "Provision the staged single-node private Kubernetes host."
  type        = bool
  default     = false
  validation {
    condition     = !var.enable_k8s || (var.enable_telemetry_pilot && !var.lab_egress)
    error_message = "The Kubernetes host requires the telemetry deployment and internet egress off."
  }
}

variable "enable_forensic_host" {
  type    = bool
  default = false
  validation {
    condition     = !var.enable_forensic_host || var.enable_telemetry_pilot
    error_message = "The forensic host requires the private telemetry network."
  }
}

variable "forensic_instance_type" {
  type    = string
  default = "m7i-flex.large"
  validation {
    condition     = contains(["m7i-flex.large", "t3.xlarge"], var.forensic_instance_type)
    error_message = "Use the Free plan pilot instance or the planned full size."
  }
}

variable "evidence_retention_days" {
  type    = number
  default = 1
  validation {
    condition     = var.evidence_retention_days >= 1 && var.evidence_retention_days <= 30 && floor(var.evidence_retention_days) == var.evidence_retention_days
    error_message = "Evidence retention must be a whole number from 1 to 30 days."
  }
}

module "evidence" {
  count          = var.enable_evidence_vault ? 1 : 0
  source         = "../../modules/evidence"
  account_id     = var.account_id
  region         = var.region
  retention_days = var.evidence_retention_days
}

output "evidence_bucket" { value = one(module.evidence[*].vault_bucket) }
output "evidence_access_log_bucket" { value = one(module.evidence[*].access_log_bucket) }

resource "aws_budgets_budget" "lab" {
  name         = "secucorp-monthly-account-spend"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  dynamic "notification" {
    for_each = { actual50 = ["ACTUAL", 50], actual80 = ["ACTUAL", 80], actual100 = ["ACTUAL", 100], forecast100 = ["FORECASTED", 100] }
    content {
      comparison_operator        = "GREATER_THAN"
      notification_type          = notification.value[0]
      threshold                  = notification.value[1]
      threshold_type             = "PERCENTAGE"
      subscriber_email_addresses = [var.budget_email]
    }
  }
}

output "firewall_instance_id" { value = module.compute.instance_id }
output "transfer_bucket" { value = one(module.telemetry[*].transfer_bucket) }
