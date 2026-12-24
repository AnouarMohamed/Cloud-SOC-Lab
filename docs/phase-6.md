# Phase 6 private Kubernetes pilot

The Phase 5 handoff review accepted the verified Wazuh-to-IRIS link and
case evidence as the completed pilot. The owner chose to keep `u3`
connected and delegated the review before moving on. Live containment,
rollback and the remaining SOAR integration are still open.

## Free-plan capacity

On 2026-12-24, AWS reported an active Free plan, about $114.22 in
remaining credits, and a Paris quota of 16 Standard On-Demand vCPUs.
Seven lab hosts were running on 14 vCPUs. The two Linux spare hosts
`u1` and `u2` were stopped. The account, credits, quota and inventory
were checked again during the Phase 5 case handoff. AWS also confirmed
the `m7i-flex.large` offering in the lab's availability zone. Repeat
these checks before starting or expanding the Kubernetes session.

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

## Approved initial deployment

The owner approved encrypted plan SHA-256
`ed832d3eccba480a18f58f6ef6db4a7c327c92b4150d3fe142cda85fb4864d42`.
OpenTofu applied the saved file with **6 additions, 2 updates, and 0
destroys**. The plan added a private `m7i-flex.large` named `k3s`, its
security group, four private connectivity rules, and the encrypted
24 GiB gp3 root disk on the instance. The existing nightly stop policy
and schedule target gained the new instance. The node uses IMDSv2
with hop limit 1. Its security group allows no inbound traffic and
limits outbound connections to the existing SSM, S3 and Wazuh paths.

Use `.local/phase-6/lab.tfvars.json` as the canonical egress-off input
for the deployed lab. It adds only `enable_k8s=true` to the Phase 4
inputs. The saved file is under `.local/phase-6/node-plan-1Ql5LN`.
The deployment used the static variables from those private inputs to
decrypt the saved plan. Keep the plan and logs in ignored storage.

The AWS Paris list price is **$0.11172 per running hour** plus
**$2.23 per month** for the 24 GiB gp3 disk before credits, requests
and transferred data. The four existing mirror sessions were kept
for this stage. The eight-host cohort uses the full 16-vCPU quota.
Keep `u1` and `u2` stopped during a combined session. General
`make start` omits `k3s`. Use an explicit host selection for later
Kubernetes sessions and check the running roster first.
[AWS regional price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/eu-west-3/index.json)

## Offline software and workload

The initial stage uses K3s `v1.36.8+k3s1` with its matching amd64
air-gap bundle, Wazuh agent `4.14.12`, and NGINX Unprivileged
`1.30.6-alpine` pinned to its amd64 manifest digest. The operator
stages the binary, image archive, and pinned DEBs through the private
SSM transfer path. The playbook checks the K3s hashes on the node
before starting K3s and checks the workload image digest before
using the manifest. [K3s release](https://github.com/k3s-io/k3s/releases/tag/v1.36.8%2Bk3s1) ·
[K3s air-gap install](https://docs.k3s.io/installation/airgap) ·
[NGINX Unprivileged](https://github.com/nginx/docker-nginx-unprivileged)

The workload enforces the Restricted Pod Security Standard, uses a
non-root container with a read-only root filesystem, and denies
namespace ingress and egress by default. Its service is ClusterIP.
Use an SSM connection and a local Kubernetes port forward for
verification. The node drops forwarded traffic to EC2 metadata
addresses. K3s rotates API audit logs and captures metadata for the
pilot namespace without recording request bodies. The Wazuh agent
collects the JSON audit log.
[K3s hardening guide](https://docs.k3s.io/security/hardening-guide) ·
[Kubernetes Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)

From the repository root, with the pinned Ansible runtime and
verified artifacts staged locally:

```bash
export PATH="$PWD/.local/bin:$PATH"
export ANSIBLE_COLLECTIONS_PATH="$PWD/.local/collections"
export LAB_ACCOUNT_ID="$(jq -er .account_id .local/phase-6/lab.tfvars.json)"
export SECUCORP_TRANSFER_BUCKET="secucorp-transfer-$LAB_ACCOUNT_ID-eu-west-3"
export SECUCORP_K8S_ARTIFACTS="$PWD/.local/phase-6/artifacts"
export SECUCORP_LINUX_DEB_DIR="$PWD/.local/phase-2-linux/packages"
(cd ansible && ../.local/ansible-runtime/bin/ansible-playbook playbooks/phase6-k8s.yml)
scripts/check-k8s
```

The verifier checks private HTTP, blocks access to metadata from an
ordinary pod, and submits an ordinary namespace pod manifest in
server-side dry run. It expects Restricted admission to reject the
manifest and matches its exact API audit ID in the Wazuh archive.
It also prints node memory, disk and load observations.

## Verified on 2026-12-24

Ansible completed with the staged artifacts and internet egress off.
The local K3s API and node were ready, CoreDNS had one ready replica,
and K3s reported secrets encryption enabled. The live workload returned
HTTP 200 through the loopback forward. The ordinary workload pod
could not open a TCP connection to EC2 metadata. Restricted admission
returned HTTP 403 for the server-side dry run. Wazuh archived the
matching `ResponseComplete` audit event from `secucorp-k3s`.

During that check, the node had 6,817 MiB of 7,776 MiB RAM available,
19,753 MiB of disk available, and a one-minute load average of 0.43.
These are observations for one workload with the initial services.
A refreshed plan returned no changes. Live EC2 checks confirmed
the encrypted disk, IMDSv2 settings, private inventory, and lack of
node security group ingress. The schedule target included the node.

Argo CD, Kyverno, Trivy and Kubernetes Traffic Mirroring are
separate stages. Measure the existing workload before adding any of
these services. Record audit ingestion, runtime alerts, and capacity
observations independently.
[K3s requirements](https://docs.k3s.io/installation/requirements) ·
[K3s resource profiling](https://docs.k3s.io/reference/resource-profiling)

## Falco runtime telemetry

Falco runs as a local service on the existing private node. It uses
the bundled modern eBPF driver and the existing K3s CRI socket for
pod metadata. The sensor has no externally reachable listener or
Kubernetes API credential. The workload rule reports shells started
in `secucorp-k8s` and omits full command lines and general
environment data. Falco writes JSON for the existing Wazuh agent.
The service uses a 512 MiB soft memory threshold and a 768 MiB
hard limit. Local log rotation retains three generations.
[Falco 0.45.2 release](https://github.com/falcosecurity/falco/releases/tag/0.45.2) ·
[Falco kernel event sources](https://falco.org/docs/concepts/event-sources/kernel/)

The pinned Linux amd64 OCI manifest is
`docker.io/falcosecurity/falco@sha256:27a94a2841d872ec5ff158f2c86a9d87b0b74503d0445d63cbd57d6d1545e102`.
Extract `/usr/bin/falco` and `/usr/share/falco/plugins/libcontainer.so`
from an unstarted local container of that image into
`.local/phase-6/falco`. The playbook verifies each file's SHA-256
after private SSM transfer. Use the same operator environment as
the K3s play, then run:

```bash
export SECUCORP_FALCO_ARTIFACTS="$PWD/.local/phase-6/falco"
(cd ansible && ../.local/ansible-runtime/bin/ansible-playbook playbooks/phase6-falco.yml)
scripts/check-falco
scripts/check-k8s
```

The runtime verifier executes a no-op shell in the existing health
pod. It matches the real syscall rule event by pod, process ID and
time, then compares its structured JSON with the event in the Wazuh
manager archive. The comparison uses Falco's top-level timestamp
and excludes the formatted `evt.time` field, whose representation
differs in the archive. The check also samples sensor memory and CPU.

On 2026-12-24, Falco detected the benign shell in the restricted
health pod and Wazuh archived the matching event from `secucorp-k3s`.
Only the scoped production rule was loaded and Falco had no TCP
listener. The service cgroup had a startup peak of about 548 MiB,
then used 38.2 MiB at the live check. Its five-second CPU sample
averaged 0.3% of one vCPU. The node had 6,735 MiB available memory.
Private HTTP, the metadata block, and the separate Kubernetes
admission audit check still passed. The refreshed OpenTofu plan
reported no changes. These measurements cover the current lab
workload and a single runtime canary.

## Indexed Kubernetes alerts

Open [SecuCorp Kubernetes telemetry](https://127.0.0.1:8443/app/dashboards#/view/secucorp-soc-kubernetes)
while the [Wazuh SSM tunnel](phase-3.md#wazuh-investigation-dashboards)
is running. The dashboard shows the two scoped alerts below.

| Rule | Signal | Pivot |
| --- | --- | --- |
| `100900` | Falco saw a shell start in a `secucorp-k8s` workload. MITRE ATT&CK `T1059.004`. | Namespace, pod and process |
| `100901` | The API audit log recorded a Pod Security admission rejection for pod creation. The alert is a policy outcome. | API audit ID, username, pod and HTTP status |

The manager accepted the rules through `playbooks/wazuh-detections.yml`
with its bundled rule validator. On 24 December 2026, both existing
checks passed and the dashboard rendered two Falco alerts and one audit
denial. Re-run the read-only indexer check for that validation window,
or substitute UTC bounds covering a later run.

```bash
export LAB_ACCOUNT_ID="$(cat .local/account-id)"
scripts/check-detections 2026-12-24T09:27:45Z 2026-12-24T09:29:00Z 100900 100901
```

Other Kubernetes audit or runtime events can remain archive-only.
The dashboard does not track uncollected Kubernetes signals.

## Recording checklist for the verified workflow

1. Set `LAB_ACCOUNT_ID` from the private Phase 6 inputs off camera.
   Show the Free plan status and the private host roster with
   account and instance IDs out of frame. Show `u1` and `u2` stopped.
2. In the local IRIS pilot, show case 2 linked to the Wazuh rule
   100110 alert. Use the case summary to describe the verified
   memory and disk evidence. Keep raw evidence and receipts off
   screen. State that the owner kept `u3` connected.
3. Run `scripts/check-k8s` on camera. Show the Ready node, private
   HTTP 200, and the blocked metadata connection.
4. Keep recording through the Restricted policy rejection and
   the Wazuh archive match for the same API audit event.
5. Run `scripts/check-falco`. Show the runtime shell event and the
   matching Wazuh archive record. Show the short sensor CPU and
   memory sample.
6. End on the resource observations and describe the sample as
   a single-workload baseline.

Voice-over

> The local IRIS case links to a real Wazuh alert. The evidence gate
> verified the memory archive and disk snapshot, and the owner kept
> the workstation connected. On the private Kubernetes node, the
> health endpoint responds through SSM. The pod cannot reach instance
> metadata. Restricted admission rejects a dry-run request, and Wazuh
> archives the matching audit event. Falco also detects a benign
> shell in the workload, and Wazuh archives that runtime event.
