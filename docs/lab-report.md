# SecuCorp Cloud SOC Lab

**From a private network event to a reviewed case and protected evidence.**

Live lab report · 24 December 2026

## What the lab demonstrates

SecuCorp is a small company network built in AWS to practise detection and
incident response. Windows and Linux hosts send telemetry to Wazuh. Network
sensors observe traffic, a local DFIR-IRIS pilot tracks cases, and an encrypted
S3 vault preserves evidence. A private Kubernetes workload extends the same
monitoring path to container activity.

The most useful result is a traceable investigation: a real network event
produced a Wazuh alert, the alert was linked to an IRIS case, and approved
memory and disk evidence was collected and verified. The owner kept the
workstation connected after acquisition.

The screenshots in this report are captures of the running applications.
Counts include normal system events and clearly identified validation
activity. Each capture has a UTC timestamp and SHA-256 in the
[screenshot index](evidence/screenshots/report-2026-12-24/README.md).

## Architecture and deployed scope

![Owner's original architecture sketch](images/owner-architecture.png)

*The owner's original design. It includes the intended full topology and
response workflow; the table below identifies the deployed subset.*
Open the [full-size architecture](images/owner-architecture.png) to read the annotations.

| Layer | What is running or verified |
|---|---|
| Private foundation | Paris VPC, segmented subnets, private SSM management, encrypted disks and internet egress disabled. OpenTofu manages infrastructure; Ansible configures hosts. |
| Windows domain | `srv-ad` and domain-joined `u3` / `PC-USER`. DNS, domain trust, Windows events and Sysmon telemetry verified. |
| DMZ | `s1` and `s2`, with a private Nginx health endpoint on `s1`. Local packet logs support correlation across destinations. |
| Network defence | `fw-nips` provides routing, firewalling and inline Suricata. A separate `nids` host runs Suricata and Zeek with four AWS Traffic Mirroring sessions. |
| Central monitoring | Wazuh manager, indexer and dashboard on `siem`; investigation views cover the fleet, identity, network and Kubernetes. |
| Case management | DFIR-IRIS runs locally over loopback HTTPS. Real Wazuh alerts are linked to review cases through the tested operator-run bridge. |
| Evidence | An encrypted memory archive, custody manifest and completed encrypted EBS snapshot exist for case 2. Stored versions and checksums passed the evidence gate. |
| Kubernetes | One private K3s node, a restricted health workload, API audit collection, Pod Security checks and Falco runtime telemetry. |

AWS route tables replace the sketch's physical switches, and Traffic
Mirroring replaces the mirror port. The deployed DMZ has two web hosts.
The combined session runs eight EC2 instances at **16 of 16 regional vCPUs**;
the two spare Linux clients stay stopped. The active AWS Free plan and
remaining credits were checked before capture. No extra infrastructure was
provisioned for this report.

## What the SIEM sees

The SOC overview brings together indexed alert volume, reporting agents,
severity and the timeline. Its 48-hour range makes it possible to move from
the fleet view to a specific event. Reporting-agent counts include historical
records from hosts that may now be stopped.

At capture, the overview showed **6,711 indexed alerts**, **29 at level 10
or higher**, and **nine reporting-agent identities** in the selected window.

![Live Wazuh SOC overview](evidence/screenshots/report-2026-12-24/wazuh-overview.png)

The identity dashboard shows authentication and endpoint activity; the
network dashboard shows packet telemetry and correlated detections. These
views use indexed records rather than decorative sample data. A rule being
installed does not establish that its scenario has been exercised. The
remaining detections still need scoped owner-run validation.

![Live Wazuh network and web dashboard](evidence/screenshots/report-2026-12-24/wazuh-network.png)

The earlier inline NIPS canary was observed in alert mode, blocked in block
mode, and returned to alert-only operation. The separate NIDS receives
mirrored packets; the [network detail capture](evidence/screenshots/report-2026-12-24/wazuh-network-details.png)
shows its Suricata observations alongside destination logs and the correlated alert.

## Following one event into a case

Wazuh rule **100110** correlates ICMP telemetry from one source across
different DMZ destinations. The original indexed match at
**23 December, 23:01:06 UTC** was linked to **IRIS alert 1 and case 2**.
This demonstrates why collecting destination logs centrally matters: the
pattern spans more than one host.

![Wazuh alert visible in IRIS](evidence/screenshots/report-2026-12-24/iris-linked-alert.png)

In case 2, the owner approved acquisition from `u3`. A Velociraptor offline
collector acquired Windows memory, and an encrypted archive of roughly
3.36 GB was stored with a custody manifest. The encrypted disk snapshot
completed. The read-only evidence gate checked the approved source, snapshot,
stored memory artifact and custody data. It passed again during this report
session without repeating either acquisition.

The vault uses KMS encryption, versioning and governance-mode S3 Object Lock.
Custody checks bind the manifests to stored versions and SHA-256 values.

![Original IRIS investigation case](evidence/screenshots/report-2026-12-24/iris-original-case.png)

The summary retains its original escalation note. The acquisition approval
and evidence status were checked separately through the case procedure.
The [earlier evidence-gate capture](evidence/screenshots/pack/07-evidence.png)
shows the completed prerequisites without exposing the acquired material.

The later core health check also matched rule 100110 at
**24 December, 09:08:10 UTC**. It became **validation case 3**, explicitly
labelled as benign ICMP health probes. This is a useful triage example:
the detection matched, and the analyst has the context needed to explain it.
Case 3 grants no authority to isolate a host or collect further evidence.

The owner deferred containment. Session interruption, preservation of SSM
access during containment, and rollback still require their own approved
live test. The prepared procedure is in the [case runbook](phase-5.md).

## Extending monitoring into Kubernetes

The K3s pilot runs a private health service with Restricted Pod Security,
a read-only container filesystem and default-deny namespace network policy.
The health endpoint returned HTTP 200 through a private forward. An ordinary
workload pod could not connect to EC2 instance metadata.

Two benign checks produced independently verifiable signals. A server-side
dry run was rejected by Pod Security, and Wazuh received its exact audit
event. A no-op shell in the existing workload produced a Falco runtime event,
which also reached Wazuh. The Kubernetes dashboard now shows the indexed
admission and runtime detections: two Falco shell alerts and one admission
denial in the captured window.

![Live Kubernetes security dashboard](evidence/screenshots/report-2026-12-24/wazuh-kubernetes.png)

![Kubernetes admission event details in Wazuh](evidence/screenshots/report-2026-12-24/wazuh-kubernetes-details.png)

These checks cover one workload. Sensor memory and CPU were measured in the
[Kubernetes runbook](phase-6.md); they are a small baseline, not a load test.

## What is complete, and what comes next

| Verified result | Remaining work |
|---|---|
| Private host management and Windows/Linux telemetry | Broader owner-run detection exercises and coverage measurement |
| Mirrored network telemetry and a tested inline NIPS canary | Further validation and central forwarding of firewall IPS alerts |
| Wazuh alert linked to a local IRIS case | Shuffle orchestration, MISP enrichment and notification delivery |
| Approved acquisition and verified memory/disk evidence | Full forensic analysis tooling and managed collection orchestration |
| Private Kubernetes health, metadata block, admission and runtime signals | Argo CD, Kyverno, Trivy and Kubernetes Traffic Mirroring |
| Containment and rollback procedure prepared | Separate owner approval and live interruption/recovery verification |

The sketch's external attacker/C2 path, six-server DMZ and complete SOAR
chain are design goals. The screenshots document the smaller deployed lab.
The owner records the final video using the [recording checklist](phase-7.md).

To resume the existing deployment, run `scripts/start-demo-lab --check`, then
`scripts/start-demo-lab` from the repository with the authorized AWS session.
The script checks account, Free plan, private routes and capacity before
starting stopped demo hosts. Cold startup after a full shutdown remains
untested. Infrastructure changes still require a reviewed encrypted OpenTofu
plan and explicit owner approval.

For the complete capture set, including identity, host breakdown and the
benign validation case, open the [screenshot index](evidence/screenshots/report-2026-12-24/README.md).
