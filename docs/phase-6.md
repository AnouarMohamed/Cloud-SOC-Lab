# Phase 6 Kubernetes preflight

Phase 5 case 2 has verified memory and disk evidence. Live containment
and the remaining response integration are still open. Keep the
Kubernetes deployment gated until the owner reviews the Phase 5 outcome.

## Free-plan capacity

On 2026-12-24, AWS reported an active Free plan, about $114.22 in
remaining credits, and a Paris quota of 16 Standard On-Demand vCPUs.
Seven lab hosts were running on 14 vCPUs. The two Linux spare hosts
`u1` and `u2` were stopped. The account, credits, quota and inventory
were checked again during the Phase 5 case handoff. AWS also confirmed
the `m7i-flex.large` offering in the lab's availability zone. Repeat
these checks after Phase 5 review before preparing a Kubernetes plan.

The planned `t3.large` is ineligible for this Free plan. The available
`m7i-flex.large` candidate has two vCPUs and 8 GiB of RAM and is Free
Tier eligible. Starting one would use the last two vCPUs while the
current seven hosts run. Its Paris Ubuntu compute list price is
$0.11172/hour before credits, disks and Traffic Mirroring. Four mirror
sessions currently target NIDS. Adding k3s as a fifth would remain
below the 10-source ceiling for an ENI target of this class. Mirror
sessions are metered while provisioned.
[AWS Traffic Mirroring quotas](https://docs.aws.amazon.com/vpc/latest/mirroring/traffic-mirroring-quotas.html) ·
[AWS Traffic Mirroring billing](https://docs.aws.amazon.com/vpc/latest/mirroring/what-is-traffic-mirroring.html)

## First deployment check

Use a single private node at `172.16.20.20` behind an opt-in
`enable_k8s` input. Keep SSM access, IMDSv2, encrypted EBS, and internet
egress off. Stage pinned packages and images before deployment. Verify
that an ordinary pod cannot reach EC2 metadata, API audit entries and
Falco alerts arrive in the existing Wazuh deployment, and the node stays
within its memory and CPU budget. Stage Argo CD, Kyverno and Trivy
individually and measure before running them together. K3s baseline
requirements cover the server itself and are not a capacity test for
the combined workload.
[K3s requirements](https://docs.k3s.io/installation/requirements) ·
[K3s resource profiling](https://docs.k3s.io/reference/resource-profiling)

No Kubernetes node or mirror session has been created. Any deployment
requires review of the encrypted plan and its incremental cost.
