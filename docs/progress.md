# Progress / session handoff

Updated 2026-12-23. Phase 1 is deployed on `main`. The Phase 2 pilot
passed its end-to-end ICMP check. The rest of Phase 2 remains open.

## Active handoff: phase 2 pilot

The owner selected a staged Free Tier pilot. `siem` and `s1` are the only
additional hosts in this stage. Read [the pilot runbook](phase-2-pilot.md)
first. It has the plan digest, billing estimates, private inputs, commands,
password location and verification criteria. The first install plan enables
temporary HTTP/HTTPS NAT. **Restoring `lab_egress=false` is part of this stage.**
The pilot infrastructure and both Ansible plays completed. Egress was restored
to off by applying the checked plan, then verifying private routes, no public IPs,
firewall startup and external HTTPS failure. The dashboard was reachable over an
SSM port forward and AWS confirmed its credential type is `SecureString`.
The DMZ agent reconnected after the firewall replacement. The initial probe
reached the dedicated log file and the Wazuh log collector read it, but the
manager archive contained no kernel-tagged nftables event. The role now gives
the filtered feed its own `secucorp-nftables` syslog tag. With egress off,
`scripts/check-telemetry-pilot` confirmed an active agent and one new manager
archive event from a real ICMP probe. The runbook records the commands and
pending checks.

Live checkpoint on 2026-12-23: `aws sts get-caller-identity` matched the
account in the private pilot inputs. A refreshed `tofu plan` in
`tofu/envs/lab` with the egress-off pilot inputs returned no changes
(detailed exit code 0). State locking was disabled for this read-only check.
An EC2 inventory query confirmed that `fw-nips` and `s1` (both `t3.small`)
and `siem` (`m7i-flex.large`) were running in `eu-west-3` without public IPs.
The follow-up telemetry check confirmed the Wazuh manager, indexer, dashboard
and agent services were active. Stop the hosts with owner approval when idle.

The owner selected an initial Windows rollout using the existing Free plan.
The approved plan deployed both hosts, and SSM and Ansible reached both.
Both Windows agents sent real PowerShell 4104 and Sysmon event 1 records
to the Wazuh manager archive with egress off.
The `secucorp.lab` domain, two synthetic users and their groups are live.
`u3` joined as `PC-USER` and passed the DNS and secure-channel checks.
A synthetic user's successful credential validation reached Wazuh as
domain controller Security events 4624 and 4776.
The [Windows rollout](phase-2-windows.md) records the saved plan, checks,
cost, and canonical inputs. The confirmed Paris Standard On-Demand
quota is 16 vCPUs. Keeping the pilot firewall and SIEM sizes, the full
Phase 2 roster would need 24 vCPUs if all hosts run together. Additional
Linux hosts and agents and the web stack remain open.
The ICMP check covered raw manager archives. Indexer queries, new TCP
connection ingestion, and scan correlation are still unverified.

Tofu format, validate, and two mocked network tests passed. Ansible syntax
passed and the SDK authenticated after adding the pinned botocore CRT extra.
All central and agent packages were installed at 4.14.12. This is the two-node
pilot; the rest of phase 2 remains open.

## Phase 1 background

- Bootstrap and dedicated seed KMS key are live. Verified S3 versioning, KMS encryption, all four public access blocks and a nonpublic bucket policy.
- Paris lab VPC and state backend are live. AWS rejected the planned `t3.medium` under this account’s Free Tier limits. The replacement plan finished deployment with a `t3.small`. Set the same variable on future plans to avoid an unintended resize.
- Verified the private instance, SSM session, nftables, blocked external HTTPS, encryption, IMDSv2, 30 appliance routes and three endpoints. Budget and night schedule exist. See [phase 1](phase-1.md) for the plan checksum and command results.
- The full fleet needs more than the current 16-vCPU Standard On-Demand quota. Check eligible instance families and remaining credits before the next deployment.
- About $37.15/month with the firewall running continuously, or $19.92/month stopped, before credits, metered usage and tax. The nightly schedule is enabled for 22:00 Africa/Casablanca.
- After phase 1 review, begin phase 2 with Wazuh and the victim systems. Live traffic between subnets, temporary egress, actual scheduled invocation, budget delivery, OIDC and remaining scanner checks are pending.
- Before applying or destroying infrastructure, save the encrypted plan, summarize changes and cost, and wait for the owner to reply `approve`. Use the exact saved plan. Keep the incident response human approval barrier.

For the workstation and planning handoff, see [phase 0](phase-0.md) and the [architecture](architecture.md).

## Working rules to preserve

Use OpenTofu only. No internet inbound/SSH/RDP. No secrets in git, user_data or
outputs. Require IMDSv2/encrypted disks/minimal roles. Egress off by default.
User supplies attack code; never write/change/extend it. External scripts ignored.
Verify scope/egress before execution; network enforcement is the actual boundary.
Human approval + memory/disk acquisition + verified evidence precede isolation.
Only real screenshots/events. Keep this file updated and stop at each phase.
