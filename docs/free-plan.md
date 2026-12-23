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

```bash
export LAB_ACCOUNT_ID="$(jq -er .account_id .local/phase-2-web/lab.tfvars.json)"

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

The three examples are different session sizes. Starting selected hosts
does not stop hosts from an earlier session. Check the current EC2 state
before switching exercises. The full eight-host fleet uses all 16 vCPUs
in the current Paris quota. Keep the current two DMZ hosts for telemetry
validation and defer additional hosts until an exercise needs them.

| Running set | vCPUs | EC2 compute per hour before credits |
|---|---:|---:|
| Firewall, SIEM, s1, u1 | 8 | $0.17072 |
| Firewall, SIEM, s1, s2, u1 | 10 | $0.18252 |
| Firewall, SIEM, srv-ad, u3 | 8 | $0.53356 |
| All eight deployed instances | 16 | $0.59256 |

The existing 198 GiB of gp3 disks, two SSM interface endpoints and KMS
keys still use credits while every instance is stopped. The stopped
baseline is about $36.43 per 730-hour month at Paris list prices before
requests, data, and other account usage. Keep using the verified nightly
stop as a fallback for instance hours. The S3 state, encrypted disks,
and endpoints preserve the lab between sessions.
