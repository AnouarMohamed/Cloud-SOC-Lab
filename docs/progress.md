# Progress / session handoff

Updated 2026-12-23. Phase 1 is deployed on `main`. Phase 2 now has eight
instances, including the Windows domain, three additional Linux hosts,
and the private Nginx health endpoint. The rest of Phase 2 remains open.

## Active handoff: phase 3 detections and NIDS plan

Phase 2 core telemetry is live and verified. Phase 3 detection work has started:
- Custom Wazuh decoders (`secucorp-nftables`) and rules (`100100`–`100800`) are
  committed in `detections/wazuh/` and deployed to `siem` via
  `ansible/playbooks/wazuh-detections.yml`, with matching Sigma files in
  `detections/sigma/` (ATT&CK v19).
- Cross-host DMZ ICMP scan correlation (`100110`, `<same_srcip />`,
  `<different_dstip />`, `<global_frequency />`) was proven negative on
  repeated pings to one host (`wazuh-logtest`) and verified live in the Wazuh
  Indexer (`wazuh-alerts-4.x-2026.12.23`) when `u3` pinged both `s1` and `s2`.
- Phase 3 OpenTofu support (`tofu/modules/mirroring/main.tf`, `nids` at
  `172.16.40.10`, `tests/nids.tofutest.hcl`) passed `tofu validate` and
  `tofu test` (`5 passed, 0 failed`).
- Saved encrypted plan `.local/phase-3-nids/nids.tfplan` (SHA-256
  `c075559c311d93d70232ac82723a63196bdc21caf1ecc93c11ab059d8fbc5af9`:
  15 to add, 2 to change, 0 to destroy) was approved and applied on 2026-12-23.
- `nids` (`i-060f32faad84c3b6e`, `m7i-flex.large`, `172.16.40.10`, no public IP,
  IMDSv2 required) is running and `Online` in SSM.
- Four Traffic Mirroring sessions (`VNI` `10001`–`10004` for `s1`, `s2`, `srv-ad`,
  `u3`) are active, and `tcpdump -ni any udp port 4789` on `nids` (`enp39s0`)
  captured live VXLAN mirrored frames from `s1` (`vni 10001`) and `srv-ad`
  (`vni 10003`) with 0 packets dropped.
- Remaining Phase 3 work: install Suricata, Zeek, ET Open rules, and Wazuh
  agent on `nids`, plus the NFQUEUE IPS alert-only/block toggle on `fw-nips`.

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
and cost. Use the latest canonical inputs documented in the
[Linux and web rollout](phase-2-linux.md). The approved plans added
`u1`, `u2`, and `s2` and allowed private HTTP to the Nginx health
endpoint on `s1`. The Linux agents and Nginx installed with internet
egress off. Wazuh archived audit events from all three new Linux hosts
and ICMP and new TCP records from `s2`. A private HTTP 200 response from
`s1` produced a matching Nginx access event in the Wazuh manager archive.

The eight deployed hosts consume all 16 Standard On-Demand vCPUs when
running together. The remaining four DMZ servers (`s3` through `s6`)
would require another eight vCPUs. Provisioning them now requires a quota
increase or agreeing which hosts to power down. The application behind
Nginx remains absent. Scan correlation (Phase 3) is still open.

The owner is staying on the AWS Free plan with no cash budget.
Use the [Free plan runbook](free-plan.md) to start and stop only the hosts
needed for a session. `make start-core` selects the six hosts needed for
a combined Windows, web and telemetry session at 12 vCPUs.
`u1` and `u2` were stopped so only the six-host core (`fw-nips`, `siem`,
`srv-ad`, `u3`, `s1`, `s2`) is running. `make check-core` passed against the
live six-host core: all six instances are private and online in SSM, all four
core Wazuh agents are active, `u3` passed AD DNS and secure-channel checks,
private HTTP returned `200` from `s1`, ICMP succeeded to `s1` and `s2`, and
all three events were archived on `siem`. A read-only Wazuh indexer query over
`https://127.0.0.1:9200` (using the local admin TLS cert) confirmed
`wazuh-alerts-4.x-2026.12.23` is `green` with 3,021 indexed documents across
the fleet (`secucorp-srv-ad`, `secucorp-u3`, `secucorp-s1`, `secucorp-s2`,
`secucorp-u1`, `secucorp-u2`, and `ip-172-16-40-20`).
Defer expansion beyond the eight deployed hosts
while the current telemetry and Windows exercises fit on those hosts.
The owner will record the final video using the Phase 7 checklist and
voice-over.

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
- Live inter-subnet traffic, temporary egress, and the scheduled stop have been observed. Budget delivery, OIDC and remaining scanner checks are pending.
- Before applying or destroying infrastructure, save the encrypted plan, summarize changes and cost, and wait for the owner to reply `approve`. Use the exact saved plan. Keep the incident response human approval barrier.

For the workstation and planning handoff, see [phase 0](phase-0.md) and the [architecture](architecture.md).

## Working rules to preserve

Use OpenTofu only. No internet inbound/SSH/RDP. No secrets in git, user_data or
outputs. Require IMDSv2/encrypted disks/minimal roles. Egress off by default.
User supplies attack code; never write/change/extend it. External scripts ignored.
Verify scope/egress before execution; network enforcement is the actual boundary.
Human approval + memory/disk acquisition + verified evidence precede isolation.
Only real screenshots/events. Keep this file updated and stop at each phase.
