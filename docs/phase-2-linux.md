# Phase 2 Linux rollout and private web telemetry

The staged rollout adds `u1` at `172.16.10.11`, `u2` at
`172.16.10.12`, and `s2` at `172.16.20.11`. All three use
`t3.micro` and encrypted 12 GiB gp3 disks. The Paris Free plan
remains active. With the five earlier instances the lab uses all
16 Standard On-Demand vCPUs available in the account.

OpenTofu uses Canonical's pinned Ubuntu 24.04 Server AMI
`ami-04d8983ffbc0a7d1b`. AWS returned it at revision 90 of
`/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id`
in Paris. EC2 confirmed all three instances have the expected private
addresses, no public IPs, encrypted disks, and IMDSv2 required.
SSM reported all three online. The enabled 22:00 Africa/Casablanca
schedule target includes all eight instance IDs.
[Canonical Ubuntu AMI discovery](https://ubuntu.com/aws/docs/aws-how-to/instances/find-ubuntu-images/)

## Approved plans

| Saved plan | SHA-256 | Applied |
|---|---|---|
| `.local/phase-2-linux/linux.tfplan` | `112efe036fec5f5dd3839aef175014287f5dd085d76c1d6417e06f9138aff32c` | 19 added, 2 changed, 0 destroyed |
| `.local/phase-2-web/web.tfplan` | `d4e9f1ea4c3227615c73b2275a66587d45bf7e0609c79bdce97e768aa22fa178` | 1 added, 0 changed, 0 destroyed |

Both plans applied on 2026-12-23 after approval. The latest private,
egress-off input is `.local/phase-2-web/lab.tfvars.json`. Earlier
input files omit resources from later rollouts. The web plan opened
only TCP port 80 to `s1` from `172.16.0.0/16`.

The three new instances add `$0.0354/hour` combined at AWS list
price, before credits. The disks add `$3.34/month`. The web plan
adds no instances or fixed charges.

## Offline installation

Use the controller environment from the [pilot runbook](phase-2-pilot.md).
Stage the pinned Ubuntu and Wazuh packages on the controller in the
directories below. Use the archive paths verified by the signed Noble
APT package index and the existing pinned Wazuh agent package. The
playbooks verify every digest before installing through APT with its
repository sources disabled. The first run showed that APT also
rejects the local file transfers with `--no-download`.
[Wazuh offline agent installation](https://documentation.wazuh.com/current/deployment-options/offline-installation/install-agents.html)

```bash
export SECUCORP_LINUX_DEB_DIR="$PWD/.local/phase-2-linux/packages"
export SECUCORP_NGINX_DEB_DIR="$PWD/.local/phase-2-web/packages"
rtk proxy ansible-playbook --syntax-check ansible/playbooks/linux-telemetry.yml ansible/playbooks/private-web.yml
rtk proxy ansible-playbook ansible/playbooks/linux-telemetry.yml
rtk proxy ansible-playbook ansible/playbooks/private-web.yml
```

`s1` serves a plain Nginx health endpoint at `http://172.16.20.10/healthz`.
The site listens on the private IPv4 address and on loopback for SSM port
forwarding. The Wazuh agent collects Nginx access and error logs alongside
the existing audit and nftables telemetry. There is no application behind
the Nginx endpoint in this rollout.

## Live checks

- OpenTofu format and validation passed, and four mocked network and
  instance checks passed. Refreshed plans reported no changes after both
  approved deployments.
- Audit and Wazuh services were active on `u1`, `u2`, and `s2`.
  A unique `auditctl -m` marker appeared in the manager archive from all
  three agents. A single ICMP echo from `u1` to `172.16.20.11` received a
  reply. A single HTTP connection attempt to the same address was refused
  because no web service runs on `s2`. Wazuh archived the corresponding
  `secucorp-icmp` and `secucorp-new-tcp` records from `s2`.
- The initial nginx reload retained the stock wildcard listeners and
  returned HTTP 404 on `/healthz`. The playbook now restarts nginx when
  the listener configuration changes and checks the loopback endpoint.
  After reboot, `nginx -t` passed and `ss -lnt 'sport = :80'` showed only
  `172.16.20.10:80` and `127.0.0.1:80`. A GET with a unique query marker
  from `u1` returned HTTP 200 and body `ok`. The Wazuh manager archive
  contained the matching `/var/log/nginx/access.log` event from `s1`.
  Public HTTPS was unreachable from `u1` during the same check.
- CloudWatch recorded one scheduler invocation in the `secucorp` group
  at 22:00 UTC. CloudTrail attributed an eight-instance `StopInstances`
  call at 22:00:08 UTC to the `secucorp-nightly-stop` role, and EC2
  confirmed that all eight stopped. Only `fw-nips`, `siem`, `s1`, and
  `u1` were restarted for the remaining HTTP and Wazuh checks.
