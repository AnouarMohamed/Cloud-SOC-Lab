# Progress / session handoff

Updated 2026-12-24. The course lab is retired. Sections below record the
historical deployment and tests.

## Teardown

- Applied the reviewed encrypted OpenTofu plans for the lab and bootstrap.
  The plans destroyed 173 and 6 resources respectively.
- Verified all ten EC2 instances were terminated. AWS reported no remaining
  lab root volumes, case snapshot, VPC, endpoints, public IPs, mirror sessions,
  S3 buckets, Parameter Store entries, nightly scheduler group or budget.
- Deleted the six reviewed evidence versions under governance retention
  during the final purge. Removed the access logs and state versions before
  deleting their buckets.
- AWS scheduled deletion of the three customer-managed keys. The seed key
  is due 31 December 2026. The lab state and evidence keys are due
  23 January 2027.
- Stopped the local Wazuh forward and dedicated browser and removed the local
  DFIR-IRIS Compose containers, networks and volumes.
- The report, presentation, screenshots, source and releases are available
  for reference. The AWS account and its separate CloudTrail deployment
  remain active.

## GHCR packaging

[Release v0.1.0](https://github.com/AnouarMohamed/Cloud-SOC-Lab/releases/tag/v0.1.0)
published nine public GHCR packages: one Python operator toolbox and eight
content bundles. All nine were pulled anonymously by digest and their exact
payloads verified against file manifests. The downloaded toolbox passed all
four command help checks and three response-gate tests without network
access. Five release-boundary tests and the package/OpenTofu GitHub CI passed.
The public release supplies nine archives, the report PDF, a digest index and
checksums; every archive manifest and asset checksum matched. Build inputs
come from the recorded Git commit and reject private inputs and raw evidence.
The [package runbook](packages.md), [digest index](releases/v0.1.0.json) and
[verification record](releases/v0.1.0-verification.json) cover usage and results.
This work made no AWS deployment change. Live AWS operations from inside the
toolbox remain untested; the release tests exercised offline behaviour.

## Phase 7 recording handoff

The [illustrated lab report](lab-report.md) and its PDF bring together the
owner's original architecture, deployed scope, live SIEM/IRIS captures and
remaining work. The [new screenshot index](evidence/screenshots/report-2026-12-24/README.md)
records capture times and SHA-256 values. The report session rechecked the
private eight-host roster and Free plan, verified case 3's alert link, and
passed the read-only case 2 evidence gate without repeating acquisition.

The [silent recording checklist](phase-7.md) and [capture index](evidence/screenshots/README.md) cover the live eight-host demonstration. The startup script passed twice on the running roster. IRIS case 2, the read-only evidence gate and both Kubernetes archive checks passed. The owner kept `u3` connected. Containment and rollback remain deferred.

The subsequent 24 December session rechecked the matching AWS account, active
Free plan ($114.22 remaining credits), eight running hosts, stopped `u1`/`u2`,
16/16 projected vCPUs and a no-change OpenTofu plan with the Phase 6 inputs.
The demo startup checks passed, including the exact Kubernetes audit and Falco
archive matches. Benign core health probes produced one indexed rule 100110
alert at 09:08:10 UTC. IRIS validation case 3 links to that real alert and labels
the activity as expected health checks, with no response authorization.

## Wazuh dashboards

The Global tenant contains four live dashboards for SOC triage, identity and
endpoint, network and web, and Kubernetes telemetry. Run `make dashboard` to
open the private SSM forward and use the links in the
[dashboard runbook](phase-3.md#wazuh-investigation-dashboards).
The Saved Objects API read back all four dashboards. Live Chromium confirmed
the alert data, including Kubernetes runtime and admission details.
The manager loaded rules `100900` and `100901`. The indexer returned two
Falco shell alerts and one Pod Security denial for the validation window.
The two Kubernetes checks used the existing lab workloads with egress off.
No OpenTofu change was needed for the dashboard work.

## Phase 6 Kubernetes pilot

- The Phase 5 review accepted the verified case handoff and evidence.
  The owner deferred containment. Live containment, rollback and the
  remaining SOAR integration stay open.
- The owner approved the encrypted Phase 6 node plan. The saved apply
  added six resources and updated the two nightly-stop resources with
  no deletion. The canonical egress-off inputs are
  `.local/phase-6/lab.tfvars.json`. A refreshed plan with these inputs
  returned no changes.
- The staged `k3s` node uses the remaining two Paris vCPUs. Stay on the
  active Free plan and keep `u1` and `u2` stopped during the combined
  eight-host session. See the [Phase 6 runbook](phase-6.md) for the
  approved plan, costs, offline setup and validation.
- The private workload returned HTTP 200, could not reach EC2 metadata
  from its pod, and produced a Restricted admission rejection in
  server-side dry run. Wazuh archived the same API audit event from
  `secucorp-k3s`. The live check recorded 6,817 MiB available memory and
  a one-minute load average of 0.43 before the runtime sensor stage.
- Falco 0.45.2 runs with modern eBPF on the existing node.
  A benign workload shell generated a Falco event that matched the
  Wazuh archive. The sensor used 38.2 MiB of memory and averaged
  0.3% of one vCPU over five seconds. The separate Kubernetes
  admission audit check also passed. Argo CD, Kyverno, Trivy and
  Kubernetes Traffic Mirroring remain separate stages.

## Phase 5 case review

- Loopback-only DFIR-IRIS is healthy. The [case runbook](phase-5.md) covers
  the pinned deployment, private TLS, and approval and evidence procedure.
- IRIS case 2 is linked to alert 1 and the real indexed Wazuh alert for
  rule 100110. A replay checked the live link and returned the existing
  pending case. No additional case was created.
- The owner approved evidence acquisition from `u3` in IRIS note 1.
  Real Windows memory was captured, then the encrypted archive and its
  custody manifest were verified in the evidence vault. Encrypted
  snapshot `snap-00b6315826430ac23` completed, the evidence gate passed,
  and its AWS metadata has its own vault receipt. The
  [case handoff](phase-5.md#resume-case-2) lists the original evidence
  and verification command. The refresh reverified the evidence gate,
  snapshot metadata vault versions, and the IRIS link to the exact Wazuh
  document. Neither acquisition was repeated.
- The [containment check](phase-5.md#case-2-containment-and-rollback) has
  a verified private SSM and HTTP keep-alive baseline. The encrypted
  preview adds a users-subnet ACL and association with exceptions for
  private SSM and its DNS dependency. The owner chose to keep `u3`
  connected for now. Refresh the baseline and obtain a new decision
  before any containment apply.
  No containment or rollback has been applied, and `u3` retains its
  original security group and the subnet's default ACL.
- Before the Phase 6 deployment, the egress-off Phase 4 inputs returned
  a no-change plan. STS matched the private account input. Seven private instances were
  running at 14 of 16 Paris Standard On-Demand vCPUs and both spare
  Linux clients were stopped. The Free plan was active with $114.22 in
  remaining credits. No AWS compute was added for the case pilot.

## Phase 4 evidence

- Use `.local/phase-4-evidence/lab.tfvars.json` as the canonical input. It
  retains the previous cohort, mirroring and egress-off setting. The vault
  plan added 15 AWS resources, including one KMS key costing about $1/month
  plus metered requests and storage. The live refresh found no changes.
- The operator uploader stored a labeled smoke file and its manifest. Both
  had SHA-256, version IDs, KMS encryption and governance retention. The
  versioned file downloaded byte-for-byte. S3 denied deletion while retained
  and denied an explicit SSE-S3 override.
- Access logging is configured and the destination is private. Delivery
  was verified during the next session with a vault configuration GET.
- The optional forensic host is disabled. Its stopped-state plan passed a
  mocked test. Volatility 3 help ran locally. The full forensic stack
  remains open. The later Phase 5 checkpoint covers real case evidence.
- Phase 4 verification details, the plan hash, and the custody procedure
  are in the [evidence runbook](phase-4.md). Seven lab instances were still
  running at verification. No new instance started in Phase 4.

## Phase 3 handoff

- The previous work deployed the Windows domain, Nginx health service, the
  staged Linux fleet, Wazuh rules and four Traffic Mirroring sessions. The
  reduced cohort keeps the 16-vCPU Free plan constraint explicit.
- The NIDS host had a running Suricata and a failed Zeek service because the
  pinned package ships no zeekctl. Standalone Zeek and offline Wazuh enrollment
  are now deployed. Both mirrored feeds were observed on NIDS and in the
  Wazuh archive. Ansible provisioned the sensors over SSM with internet egress off.
- NFQUEUE is deployed on the firewall for routed DMZ HTTP. The canary passed
  in alert mode, was blocked in block mode, and alert-only was restored.
- The Wazuh indexer returned one historical cross-host scan match for rule
  100110. The SOC dashboard suite is live. Other
  rules' owner-run exercise evidence are still pending.
- Use the private egress-off inputs at .local/phase-3-nids/lab.tfvars.json
  for future plans. They retain Windows, web, NIDS and Traffic Mirroring.
  See the Phase 3 runbook for the plan digest and exact checks. The ordinary
  use of the firewall stage transfer bucket does not enable general egress.
- Next: review this phase before provisioning new components. Keep the Free
  plan budget and quota in view. Phase 4 evidence storage and forensic
  preparation remain open. The raw evidence and attack workflow have not
  been exercised.
- On the last inventory check, the seven core-plus-NIDS instances were running.
  The two extra Linux user instances were stopped. No active host had a public
  IP. The nightly stop schedule remains configured for 22:00 Casablanca.

## Phase 2 background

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
Nginx remains absent. Scan correlation was verified in Phase 3.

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
The owner will record the final video using the Phase 7 checklist.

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
- Before applying or destroying infrastructure, save the encrypted plan,
  summarize the changes and cost, and wait for the owner's approval of
  that exact file. Keep the incident response human approval barrier.

For the workstation and planning handoff, see [phase 0](phase-0.md) and the [architecture](architecture.md).

## Working rules to preserve

Use OpenTofu only. No internet inbound/SSH/RDP. No secrets in git, user_data or
outputs. Require IMDSv2/encrypted disks/minimal roles. Egress off by default.
User supplies attack code; never write/change/extend it. External scripts ignored.
Verify scope/egress before execution; network enforcement is the actual boundary.
Human approval + memory/disk acquisition + verified evidence precede isolation.
Only real screenshots/events. Keep this file updated and stop at each phase.
