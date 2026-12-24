# Operating the lab on the AWS Free plan

Keep the AWS account on its active Free plan. AWS covers eligible usage
with credits on this plan. The plan ends when credits run out or at
expiration, whichever comes first. Check the live balance before a long
lab session:

```bash
aws freetier get-account-plan-state --region us-east-1 \
  --query '{Plan:accountPlanType,Status:accountPlanStatus,Credits:accountPlanRemainingCredits,Expires:accountPlanExpirationDate}'
```

Normal usage on the Free plan does not incur a cash charge. The credit
balance drops while retained resources are in service. Stay on the Free
plan and use the AWS account plan status as the source of truth.
[AWS Free account plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html)

## Run one exercise at a time

Use the approved lab account ID with the existing Makefile. `LAB_HOSTS`
selects the comma-separated names to start or stop. An omitted selection
keeps the existing all-host behavior. The start command checks that the
account is on the active Free plan before starting an instance.

## Six-host core

Use `make start-core` for the combined Windows, web and telemetry session.
It selects `fw-nips`, `siem`, `srv-ad`, `u3`, `s1` and `s2`. These
are the existing firewall and private routes, central Wazuh services,
domain controller, domain-joined Windows workstation, and two distinct
DMZ telemetry sources. `s1` serves the private Nginx health endpoint.
`u1` and `u2` remain available for Linux client exercises when needed.

The six hosts fit together at 12 of 16 vCPUs. Four vCPUs remain for later
work, subject to instance eligibility and credits. This is the combined
core session. Dedicated NIDS, SOC and forensics services are outside
this roster and would exceed the remaining capacity together.
Windows domain access, private HTTP and the two DMZ telemetry paths were
verified in their rollout checks. Before recording, run `make check-core`.
It checks the running core hosts and their private routes, waits for SSM
and the Wazuh agents, and verifies domain DNS and trust from `u3`. It
sends one HTTP request to `s1` and one ICMP echo request to each DMZ host,
then checks Wazuh's manager archive for the new events.

Start the six after a full stop, or explicitly stop `u1` and `u2` first
if they are running. `make start-core` leaves unselected hosts alone.
At list price, running six saves `$0.0236/hour` in compute compared with
all eight. Storage and endpoint costs stay the same while the two spare
hosts are stopped.

```bash
export LAB_ACCOUNT_ID="$(jq -er .account_id .local/phase-2-web/lab.tfvars.json)"

# Start the combined session. Pause any unused Linux clients first.
make stop LAB_HOSTS=u1,u2
make start-core
make check-core

# Wazuh and the private Nginx health endpoint, with u1 as a client.
make start LAB_HOSTS=fw-nips,siem,s1,u1

# Add s2 for a second DMZ telemetry source when needed.
make start LAB_HOSTS=s2

# Pause the Linux-only hosts before a Windows and AD session.
make stop LAB_HOSTS=s1,s2,u1,u2
make start LAB_HOSTS=fw-nips,siem,srv-ad,u3

# Stop all lab compute after the session.
make stop
```

These examples are different session sizes. Starting selected hosts
does not stop hosts from an earlier session. Check the current EC2 state
before switching exercises. The full eight-host fleet uses all 16 vCPUs
in the current Paris quota. Keep the current two DMZ hosts for telemetry
validation and defer additional hosts until an exercise needs them.

| Running set | vCPUs | EC2 compute per hour before credits |
|---|---:|---:|
| Firewall, SIEM, s1, u1 | 8 | $0.17072 |
| Firewall, SIEM, s1, s2, u1 | 10 | $0.18252 |
| Firewall, SIEM, srv-ad, u3 | 8 | $0.53356 |
| Firewall, SIEM, srv-ad, u3, s1, s2 | 12 | $0.56896 |
| All eight deployed instances | 16 | $0.59256 |

The existing 198 GiB of gp3 disks, two SSM interface endpoints and KMS
keys still use credits while every instance is stopped. The stopped
baseline is about $36.43 per 730-hour month at Paris list prices before
requests, data, and other account usage. Keep using the verified nightly
stop as a fallback for instance hours. The S3 state, encrypted disks,
and endpoints preserve the lab between sessions.

## Kubernetes session

The Phase 6 node adds two vCPUs and 24 GiB of encrypted gp3 to the
seven-host core-plus-NIDS session. Keep `u1` and `u2` stopped while
those eight hosts run. Use explicit `LAB_HOSTS` selections during this
session. The ordinary start command omits `k3s` itself and can still
select the two Linux spares. The nightly stop includes `k3s`. See the
[Phase 6 runbook](phase-6.md) for the incremental compute and disk
cost.
