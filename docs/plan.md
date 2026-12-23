# SecuCorp implementation plan — phase 0

Prepared 2026-12-23. Documentation only; stop for review before phase 1.

## Decisions and budget

Owner reports approximately **$70 AWS credits**. Credit balance, expiry, eligible
services and Marketplace exclusions have not been checked. Recommend a $50/month
budget, actual/forecast notifications at 50/80/100%, and nightly stop at 22:00
`Africa/Casablanca`. A budget is an alert, not a spending cap. Notification email
is still needed; keep it in ignored configuration, not this public repository.

Owner selected: create a dedicated seed KMS key; attacker uses SSM-native transfer
with no S3 API exception; SOC gets 32 GiB for concurrent services. Proposed SOC
size becomes `t3.2xlarge` (8 vCPU), replacing `t3.xlarge`. This is a capacity
recommendation, not a tested sizing guarantee. Start with small retention and
measure memory, disk and CPU; 16 GiB is not a sound assumption for all four
stacks plus their databases/search engines concurrently.

Phase 1 creates only bootstrap, routing, endpoints, firewall, budget and stop
schedule. Victims and SOC are added in their phases. Avoid a continuously running
full fleet. Keep forensic off by default; Kubernetes absent until phase 6.

## Topology

One AZ in `eu-west-3` by default; selectable region/AZ after availability checks.
VPC `172.16.0.0/16`, no IPv6, no internet inbound rules, no public SSH/RDP.

| Subnet | Hosts (final octet) | Instance type | OS |
|---|---|---|---|
| edge 172.16.0.0/24 | fw-nips .10 | t3.medium | Ubuntu 24.04 |
| users 172.16.10.0/24 | u1 .11, u2 .12; u3 .13 | micro, micro, medium | Ubuntu; u3 Windows 2022 |
| dmz 172.16.20.0/24 | s1 .10; s2–s6 .11–.15; k3s .20 | small; 5×micro; large | Ubuntu 24.04 |
| servers 172.16.30.0/24 | srv-ad .10 | t3.medium | Windows 2022 |
| security 172.16.40.0/24 | nids .10, siem .20, soc .30 | large, xlarge, **2xlarge** | Ubuntu 24.04 |
| forensic 172.16.50.0/24 | forensic .10 | t3.xlarge, stopped | Ubuntu 24.04 |
| fake-internet 172.16.66.0/24 | attacker/C2 .10 | t3.medium | Kali Marketplace |

All abbreviated types above are t3. k3s exists only with `enable_k8s=true`.

## Cost model (USD, provisional, before tax)

These are planning allowances, not an account-specific AWS quote. Refresh Paris
rates, Windows licensing, Marketplace charges and current credits before each
saved plan. Assume on-demand, 730 hours/month, one AZ, no Savings Plans/free tier
discounts, no NAT gateway. Original 16 GiB SOC fleet: 7 micro Linux, 1 small Linux,
2 medium Linux, 2 medium Windows, 1 large Linux, 2 xlarge Linux. SOC upgrade adds
the difference between xlarge and 2xlarge.

| Charge | Planning basis | Monthly allowance |
|---|---|---:|
| Baseline compute with original 16 GiB SOC | 15 instances, Windows included | $600–750 |
| Selected 32 GiB SOC increment | xlarge → 2xlarge | $138–170 |
| EBS | roughly 1 TiB gp3 across fleet; retained while stopped | $90–120 |
| Interface endpoints | 2–4 services × 730 h × roughly $0.01/h, plus data | $15–35 |
| Traffic Mirroring | 8 sources × 730 h × provisional $0.015/h | $87.60 |
| One public IPv4 for fw | 730 h × $0.005 | $3.65 |
| KMS, S3, snapshots, logs and requests | modest evidence volumes, short retention | $10–50 |
| **Selected full fleet, forensic/k3s off** | sum rounded; no credit deducted | **$945–1,220/month** |
| Optional forensic + k3s continuously on | extra compute, mirror source and storage | **+$220–280/month** |

The published Linux t3.medium Paris rate is $0.0472/h; the table deliberately
uses ranges for the complete fleet until AWS regional pricing is collected.
The mirror unit price above is AWS's Ohio example, **not a verified Paris rate**.
Sources: [EC2 Paris reference](https://comparecloudservices.com/providers/aws/services/amazon-ec2/pricing/t3-medium),
[VPC pricing](https://aws.amazon.com/vpc/pricing/),
[PrivateLink](https://aws.amazon.com/privatelink/pricing/),
[EBS](https://aws.amazon.com/ebs/pricing/).

Phase-1 allowance: firewall roughly $34.46/month, 20 GiB EBS roughly $2/month,
2–3 endpoints roughly $14.60–21.90/month, IPv4 $3.65/month, plus KMS/storage/logs:
**about $58–70/month if left deployed/running**. Even phase 1 can exhaust credits.
For a seven-day phase-1 exercise with 20 firewall runtime hours, allow roughly
$7–12 before unusual data usage. Plan a short exercise and reviewed teardown.

Full fleet short-session envelope: roughly $1.15–1.45/runtime hour for selected
compute; 20 hours roughly $23–29. Add persistent storage/endpoints/mirroring and
evidence charges. Twenty runtime hours is NOT a guarantee of fitting $70 if the
lab stays provisioned for a month. Reserve at least $20 for residual charges.
Mirroring can remain billable with stopped sources while sessions remain.
T3 unlimited credits can add cost; use standard credits initially, measure
throttling, and explicitly review any change. Marketplace/software, remote model
API, large snapshots, CPU surplus and high log volumes can exceed these ranges.

## Quotas and feasibility checks

Original requested fleet: 34 vCPU normally, 38 with forensic, 40 with k3s too.
Selected 32 GiB SOC: **38 normally, 42 with forensic, 44 with k3s too**. Request
at least **48 Standard On-Demand vCPUs** in eu-west-3, plus headroom for existing
workloads. Actual account quotas and capacity remain unknown until login works.
Also check VPC/subnet route tables, ENIs, security groups, public IPv4/EIP,
interface endpoints and concurrent SSM sessions. No quota changes submitted.

Current [AWS source support](https://docs.aws.amazon.com/vpc/latest/mirroring/traffic-mirroring-sessions.html)
lists T3. Validate selected sizes/API acceptance in region during phase 3.
Eight source ENIs (s1–s6, u3, srv-ad), nine with k3s. The t3.large target falls
under the [10-source limit](https://docs.aws.amazon.com/vpc/latest/mirroring/traffic-mirroring-quotas.html),
leaving one spare after k3s. Exceeding it requires another target/design review,
not an assumed quota increase. NFQUEUE/Zeek/mirror throughput needs measurement.

## Network, identity and scope controls

- Per-subnet route tables carry explicit destination-subnet /24 routes to the
  fw-nips ENI, symmetrically. Disable source/destination checks on the firewall.
  Its edge route table uses the VPC local route for return forwarding and IGW
  only for permitted egress. No route back to itself. Same-subnet traffic does
  not traverse this firewall; host controls and mirrors cover that visibility gap.
- Lab SGs allow intended lab attack paths; nftables handles filtering. Broad
  lab allow rules must not accidentally include protected management services.
  Endpoint SGs restrict 443, nids accepts mirror VXLAN UDP 4789, and host nftables
  protects management ports even for traffic originating in their own subnet.
- `lab_egress=false` by default. With true, firewall NAT supports installations;
  no attack execution. Stop attacker before temporary installation egress.
  Restore false and verify it before any user-run exercise. Disabling egress
  must invalidate existing NAT/conntrack flows, not just block new connections.
- SSM/ssmmessages private endpoints and S3 gateway endpoint maintain private
  management. Determine ec2messages need from pinned agent support. KMS/logs
  endpoints only where the selected session/logging design needs them.
- Attacker can reach victim subnets and SSM endpoints only; no SOC/SIEM UIs,
  evidence, arbitrary AWS APIs or public internet. No S3 gateway association on
  attacker route table. Restrict DNS to prevent arbitrary external DNS queries;
  link-local DNS/IMDS need explicit host/Resolver controls, not just fw routes.
- Optional `agent_api_host` is empty (disabled) until supplied. An HTTPS CONNECT
  proxy on fw allows only that exact hostname:443 from 172.16.66.10; reject
  literal IPs, suffix matches, private/link-local resolutions and redirects to
  other hosts. Log destination/time/status, never authorization headers or
  bodies. Keep `lab_egress=false`; no generic attacker NAT exception. TLS tunnel
  logs show CONNECT requests, not individual encrypted HTTP requests. If every
  model request must be logged, use an application-aware fixed-upstream relay;
  settle that choice when the API host/provider is known.
- `make kill-switch` must block attacker at firewall and apply an AWS control
  that terminates existing flows (stateless subnet NACL or instance stop).
  SG swaps alone do not guarantee immediate tracked-flow termination. Preserve
  operator recovery and verify active connections actually stop.
- IMDSv2 required; encrypted gp3; victim and attacker IAM permissions scoped to
  SSM operation only. Do not grant blanket Parameter Store reads. Controller
  injects per-host secrets over encrypted SSM; `no_log`, no shell history, no
  credentials in user_data, outputs, traces, screenshots or git.
- Ansible dynamic `aws_ec2` inventory + `amazon.aws.aws_ssm` for ordinary hosts.
  It uses a dedicated short-lived provisioning S3 bucket via presigned URLs,
  no instance S3 IAM rights. Attacker instead uses SSM-native provisioning and
  transfer, as approved; no evidence bucket or staging S3 access.

References: [AWS middlebox routing](https://docs.aws.amazon.com/vpc/latest/userguide/route-table-options.html),
[Ansible transfer requirements](https://docs.ansible.com/projects/ansible/latest/collections/amazon/aws/aws_ssm_connection.html).

## Bootstrap and apply contract

Create the approved seed KMS key using AWS CLI during phase 1, then import it for
managed lifecycle. Do not create it in phase 0. Its ARN is nonsecret local config.
Use it to encrypt the very first local bootstrap state and saved plan. Create
state bucket, versioning, public-access block, TLS policy and KMS protection;
migrate the already-encrypted state to S3 with `use_lockfile=true`. Prefer separate
state-encryption keys per state. Protect keys from deletion while state/evidence
still needs them. No plaintext fallback or guessed bootstrap credentials.

Before EVERY apply/destroy: validate, create encrypted plan with `-out`, record
plan SHA-256 plus source commit/account/region, summarize resource changes and
incremental + residual cost, wait for literal owner `approve`, then apply that
exact saved plan. Destroy uses `tofu plan -destroy -out=...` then approved saved
plan apply, not an unreviewed direct destroy. Replan invalidates approval.
No CI auto-apply; short-lived GitHub OIDC trust restricted to this repo/ref or
protected environment. PR checks from untrusted forks receive no AWS privileges.

[OpenTofu encryption](https://opentofu.org/docs/language/state/encryption/),
[S3 locking](https://opentofu.org/docs/language/settings/backends/s3/).

## Phase deliverables and acceptance

| Phase | Work | Must verify before declaring success |
|---|---|---|
| 0 | Workstation, architecture, version register, costs and risks | Command results, blockers, owner review; no resources |
| 1 | Bootstrap, network, nftables, alert-only inline Suricata, SSM, budget, scheduler | Encrypted saved-plan approval; SSM with egress off; no internet inbound; symmetric routes; stop/start; scheduled stop; notification delivery |
| 2 | Wazuh, victims, AD secucorp.lab, fake users/groups, u3 join, auditd/Sysmon/PowerShell logs, DVWA/Nginx | Agent health; domain login; test event ingestion; ICMP/new-connection nftables logs on every DMZ host; internal-only web |
| 3 | Mirroring, VXLAN processing, Zeek, ET Open, IPS toggle, rules and dashboard | Actual packets and logs from each source; alert-only vs block; cross-agent scan correlation; indexer results for owner-run tests |
| 4 | Kali/Caldera/Atomic installation, external-run runbook, forensic host/tools, evidence vault | Marketplace subscription; negative scope checks; kill-switch; tool versions; evidence upload/hash/retention; no custom attack code |
| 5 | Shuffle/IRIS/MISP/Velociraptor, evidence-first response, Grafana/Prometheus, CloudTrail/Flow Logs | Case + notify; human approval barrier; memory and EBS acquisition then verified hashes in S3 BEFORE isolation; failure paths do not isolate |
| 6 | Optional k3s, weak app/SA in own namespace, GitOps, Kyverno, policies, Trivy, Falco | Mirror source nine; IMDS blocked from pods incl. host-network exceptions; API/audit ingestion; audit/open vs enforcement demo |
| 7 | Playwright over SSM, real screenshots and story video | Owner runs attack/clicks approve; secret-safe capture, UTC index, missing-capture list, no mock results |

Each phase commits progressively, records exact commands/results/untested items,
provides a short runbook, and stops for review. `make start` starts only intended
phase hosts; forensic stays excluded by default. `make stop` targets all tagged
lab instances. At phase ends remind owner of running instances and stop if agreed.
Stopping EC2 is not teardown and does not eliminate all charges.

## Detection and response contract

Reserve custom Wazuh IDs 100000+ with matching Sigma files. Cover SSH/RDP/AD brute
force, success after failure bursts, accounts/privileged membership, encoded
PowerShell and discovery, services/tasks, SQLi/upload/webshell, log clearing,
outbound volume, network scan and reverse connection. Each maps to a validated
ATT&CK v19 technique and has a UTC-window indexer query and expected evidence.
User supplies/runs every attack; do not author, modify or extend attack scripts.

First demo: u3 reverse connection to Caldera, then DMZ ping scan. Correlate ICMP
logs across distinct destination hosts using common source and time window;
ordinary per-agent frequency rules are insufficient. Prove no false aggregation
from repeated pings to only one host. The dashboard shows authentication,
severity, source IPs and per-host event counts. Phase 3 fixture/log tests can
precede phase 4 live attack; clearly distinguish them from live proof.

SOAR ordering: enrich → case → notify → WAIT for human approval → memory dump
and EBS snapshot → complete/check acquisition → export artifact(s), SHA-256 and
manifest into evidence bucket → verify durable upload/version IDs → isolate.
An EBS snapshot is not a file with a useful whole-file hash: record snapshot ID,
capture completion/time and export/hash acquired disk artifacts separately.
Never imply a disk snapshot contains volatile RAM. Use idempotent operation IDs,
fail closed on missing evidence, and retain the approval/acquisition audit trail.
Victims receive no EC2/S3 IAM expansion; evidence upload goes through the trusted
collector. Acquisition of one compromised host must not expose other evidence.

Evidence bucket: versioning, governance Object Lock (propose 1-day retention),
customer KMS key, public access blocked, access logs into a separate log bucket,
UTC custody records with operator, source, artifact hash, version ID, snapshot
ID and transfer history. Do not silently bypass governance retention to destroy;
report retained versions and residual charges for a later approved teardown.

## Risks and remaining questions

1. AWS session expired; identity, quotas, prices, credits and AMIs unverified.
2. $70 cannot sustain the full lab for a month. Check billing daily during work.
3. Email/SNS subscription confirmation still needed; notifications cannot be
   accepted as working until delivered. Exact credit expiry needs console check.
4. Subscribe to the official Kali Marketplace listing linked from Kali docs;
   do not use one-click launch. Marketplace eligibility is not assumed.
5. `agent_api_host` and model request-logging design remain unset; proxy off.
6. Later-phase version/digest locks remain pending (see versions.md).
7. Single AZ/firewall is a deliberate failure point. Management endpoint routing
   through it requires boot ordering and SSM recovery testing.
8. Tiny Linux victims may struggle with agents; Windows 4 GiB may be slow during
   AD/setup; sensor and SOC capacity are untested. Keep logs bounded.
9. No ingress from the internet does not make intentionally weak services safe
   on management paths. Verify negative paths from attacker and compromised victims.
10. KMS deletion windows and Object Lock can delay full cleanup; document residual
    costs. `make stop` cannot remove endpoint/EBS/mirror charges.
