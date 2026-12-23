# Progress / session handoff

Updated 2026-12-23. Phase 1 is deployed on `main`. Phase 2 pilot is underway.

## Active handoff: phase 2 pilot

The owner selected a staged Free Tier pilot. `siem` and `s1` are the only
additional hosts in this stage. Read [the pilot runbook](phase-2-pilot.md)
first. It has the plan digest, billing estimates, private inputs, commands,
password location and verification criteria. The first install plan enables
temporary HTTP/HTTPS NAT. **Restoring `lab_egress=false` is part of this stage.**
The install apply created the pilot nodes and most resources, but AWS rejected
EIP association while the old firewall instance was terminating. The retry
completed, and all three hosts registered with SSM. Ansible is provisioning
the guests with temporary egress enabled. The first SIEM install left only the
indexer installed. The retry completed the SIEM under a separate systemd job.
The interactive Ansible connection stalled during polling, so controller-side
verification now uses SSM Run Command. Ansible resumed postinstall work in
`.local/pilot/ansible-finalize.log`. The checked egress-off plan exists. See the
runbook for its digest.

Tofu format, validate, and two mocked network tests passed. Ansible syntax
passed and the SDK authenticated after adding the pinned botocore CRT extra.
No live package or agent verification had completed when this handoff was written.

## Phase 1 background

- Bootstrap and dedicated seed KMS key are live. Verified S3 versioning, KMS encryption, all four public access blocks and a nonpublic bucket policy.
- Paris lab VPC and state backend are live. AWS rejected the planned `t3.medium` under this account’s Free Tier limits. The replacement plan finished deployment with a `t3.small`. Set the same variable on future plans to avoid an unintended resize.
- Verified the private instance, SSM session, nftables, blocked external HTTPS, encryption, IMDSv2, 30 appliance routes and three endpoints. Budget and night schedule exist. See [phase 1](phase-1.md) for the plan checksum and command results.
- The full fleet needs more than the current 16-vCPU Standard On-Demand quota. Check eligible instance families and remaining credits before the next deployment.
- About $37.15/month with the firewall running continuously, or $19.92/month stopped, before credits, metered usage and tax. The nightly schedule is enabled for 22:00 Africa/Casablanca.
- After phase 1 review, begin phase 2 with Wazuh and the victim systems. Live traffic between subnets, temporary egress, actual scheduled invocation, budget delivery, OIDC and remaining scanner checks are pending.
- Save and verify each encrypted infrastructure plan and review costs before using it. The owner granted standing authorization for infrastructure. Keep the incident response human approval barrier.

For the workstation and planning handoff, see [phase 0](phase-0.md) and the [architecture](architecture.md).

## Working rules to preserve

Use OpenTofu only. No internet inbound/SSH/RDP. No secrets in git, user_data or
outputs. Require IMDSv2/encrypted disks/minimal roles. Egress off by default.
User supplies attack code; never write/change/extend it. External scripts ignored.
Verify scope/egress before execution; network enforcement is the actual boundary.
Human approval + memory/disk acquisition + verified evidence precede isolation.
Only real screenshots/events. Keep this file updated and stop at each phase.
