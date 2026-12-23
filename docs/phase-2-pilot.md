# Phase 2 telemetry pilot

The Free Tier pilot is limited to the existing firewall, `siem` and `s1`. In
`eu-west-3a` it uses six vCPUs against the account quota of 16. `siem` is an
eligible `m7i-flex.large` with 8 GiB of RAM and 50 GiB gp3. Its two vCPUs and
disk are below Wazuh's recommendation for a standard deployment. Use this
host to test one-agent ingestion. `s1` is an eligible `t3.small` with 12 GiB gp3.
The Canonical Noble AMI remains `ami-04d8983ffbc0a7d1b`. Windows Server 2022
SSM discovery returned `ami-0a3a406f4b4e292f6` at parameter revision 75, but the
pilot does not create Windows hosts.

The SIEM dashboard has no security group ingress. Reach it with SSM port
forwarding. Only `s1` can reach agent ports 1514 and 1515. Both hosts use a
dedicated private S3 transfer bucket and presigned objects for Ansible. Their
instance role has only SSM agent communication permissions. The transfer
bucket uses SSE-S3, HTTPS and one-day object expiry. It is separate from state
and evidence. Do not stage credentials in it.

## Cost and current plans

AWS Price List rates in Paris are $0.11172/hour for `m7i-flex.large` and
$0.0236/hour for `t3.small`. All three instances total $0.15892/hour. At 730 hours
the pilot is approximately $141.68/month before credits, requests and tax.
The stopped baseline is approximately $25.67/month, mainly endpoints, disks and
KMS. Temporary install egress adds $0.005/hour for a firewall IPv4 address.
Keep sessions short and stop pilot hosts between uses.

Private files live under `.local/pilot/`, which is ignored by Git and protected
with umask `077`. `.local/pilot/lab.tfvars.json` is the canonical **egress-off**
input and contains the private budget email. Set egress on only for a checked
install plan. The install plan is `.local/pilot/install.tfplan`, SHA-256
`43a9d5e394a5305a2cc2d942d013c441fe9c4d8ad8bcc9c330bf345dfd96d2b4`.
It adds 32, changes 2, and replaces the firewall instance while retaining its
ENI, subnet and private IP. No attack or exercise runs during installation.
The first apply partially completed because AWS rejected association of the
temporary Elastic IP while the previous firewall was stopping. A checked retry
separated allocation from association and applied 2 additions and 1 deletion.
Retry plan SHA-256 `3f3ba5e6bed82254e8646f730c3542f3b493ad122c9b0fcc4e28df7a3583e165`.
The egress-off plan is `.local/pilot/isolate-network.tfplan`, SHA-256
`796ce51ccc11f13456e53e45c7c2cc24ba962871969cfcaf6801df6d08d5975b`.
It removes temporary internet access and replaces the firewall again, while
keeping both pilot nodes. Recheck against live state before using it after a pause.

## Resume from the checkout

Stay on `main` in `/home/anouar/secucorp-cloud-soc-work/Cloud-SOC-Lab`. Run
commands through `rtk`. `.local/bin` holds verified OpenTofu and Session Manager
plugin binaries. The controller virtual environment is `.local/ansible-runtime`.
If missing, use Ansible Core 2.21.4, boto3 1.45.8 and `botocore[crt]==1.45.8`,
with `amazon.aws` 12.1.0 installed into `.local/collections`. The CRT extra
enables the AWS CLI login session for boto. Keep credentials out of output.

After the install apply completes and both nodes register with SSM:

```bash
export PATH="$PWD/.local/bin:$PWD/.local/ansible-runtime/bin:$PATH"
export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"
export ANSIBLE_COLLECTIONS_PATH="$PWD/.local/collections"
export TF_VAR_encryption_key_arn="$(cat .local/lab-key-arn)"
export SECUCORP_TRANSFER_BUCKET="$(rtk proxy tofu -chdir=tofu/envs/lab output -raw transfer_bucket)"
rtk proxy ansible-inventory --graph
rtk proxy ansible-playbook ansible/playbooks/telemetry-pilot.yml
```

The installer is locked to Wazuh 4.14.12 by SHA-256 and package verification.
The agent package is checked against the vendor package-index digest. `auditd`
uses the pinned Ubuntu Noble package. The installer-generated dashboard password
is stored at `/secucorp/pilot/wazuh/dashboard-admin` as a SecureString. Tasks
that handle generated credentials use `no_log`. If the assistant fails, inspect
service health and a sanitized log on the SIEM. Its transcript may contain a
password. Never print or upload it. The role removes it after secure storage.

The first install attempt left only the indexer installed. A process check
confirmed the assistant had exited and the manager and dashboard were absent.
The playbook now launches the assistant in `secucorp-wazuh-install.service`
and polls the exit status over SSM. The first retry ran with
`-e pilot_repair_partial_install=true` on the fresh, incomplete pilot host.
That flag invokes the vendor's overwrite mode. Leave it off on any host with
existing events or configuration. Inspect `.local/pilot/ansible-retry.log` and
`systemctl show secucorp-wazuh-install.service` before rerunning.

After provisioning, use `.local/pilot/lab.tfvars.json` without an egress override
to save a second encrypted plan, verify the changes and apply it. A firewall
replacement is expected. Verify the EIP and private default routes were removed.
Update `.local/firewall-id` from `tofu output -raw firewall_instance_id` after each
replacement. Do not assume the phase 1 instance ID still exists.

## Verification and stop

To open the dashboard, set `siem` to the running `siem` instance ID and use the
Session Manager plugin on the checkout PATH:

```bash
rtk proxy aws ssm start-session --region eu-west-3 --target "$siem" \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["443"],"localPortNumber":["8443"]}'
```

Open `https://localhost:8443` and use the dashboard certificate from this
deployment. The `admin` password is in the SecureString named above. Keep it out
of console transcripts and screenshots.

Check Wazuh services and installed versions through SSM. Confirm `secucorp-s1`
is an active agent with `/var/ossec/bin/agent_control -l`. Run
`rtk proxy ./scripts/check-telemetry-pilot` with `LAB_ACCOUNT_ID` set. It sends
one ordinary ICMP health probe from the firewall to `172.16.20.10` and checks
for a new event in the manager's `/var/ossec/logs/archives/archives.json`.
This checks ingestion. The multi-host Ping Scan rule belongs to phase 3.
Return raw archives to the agreed retention before general use.

### ICMP verification on 2026-12-23

The first probe appeared in `/var/log/secucorp-telemetry.log` and incremented
the Wazuh agent's collector counter. A separate userspace diagnostic message
from the same file reached the manager archive. The kernel-tagged nftables
record did not. The Wazuh firewall decoder can discard kernel records that
lack an allow/drop action. The rsyslog output for the dedicated feed now uses
the `secucorp-nftables` tag and preserves the timestamp, hostname, and packet
fields. [Wazuh firewall logging issue](https://github.com/wazuh/wazuh/issues/7706)

To reconfigure the existing agent without pulling packages, use the controller
environment above and run:

```bash
rtk proxy ansible-playbook --syntax-check ansible/playbooks/telemetry-pilot.yml
rtk proxy ansible-playbook ansible/playbooks/telemetry-pilot.yml \
  --limit pilot_agent --skip-tags pilot_packages
export LAB_ACCOUNT_ID="$(jq -er .account_id .local/pilot/lab.tfvars.json)"
rtk proxy ./scripts/check-telemetry-pilot
```

Syntax passed. The agent play finished with 9 successful tasks, including
2 changes, and no failures. `rsyslogd -N1` passed on `s1`. The telemetry
check confirmed all three central Wazuh services were active and the agent
was connected. One echo request sent from `fw-nips` to `172.16.20.10`
received a reply and produced one new matching event in
`/var/ossec/logs/archives/archives.json`. The check used the egress-off
deployment. New TCP connection ingestion, alerting, indexing, and scan
correlation were outside this verification.

Measure connectivity again with egress off. Use `make stop` with the reviewed
`LAB_ACCOUNT_ID` after verification to save credits. Stop retains the EBS disks,
endpoints and keys. Record power state and untested items in [progress](progress.md).

The staged pilot excludes AD, domain join, Sysmon, Windows event forwarding,
other DMZ hosts and the DVWA reverse proxy. Those checks remain pending.
