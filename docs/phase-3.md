# Phase 3 sensor and detection runbook

The Free plan deployment has four mirrored source ENIs for `s1`, `s2`,
`srv-ad` and `u3`. NIDS is an `m7i-flex.large` at `172.16.40.10`.
The reduced cohort uses four of the ten source slots on this target.

## Resume and cost

Use the checkout on `main` and `.local/phase-3-nids/lab.tfvars.json` for the
encrypted lab root. That file extends the Phase 2 web inputs with NIDS and
Traffic Mirroring enabled and keeps `lab_egress=false`. The two user Linux
instances can stay stopped during the seven-host session. At two vCPUs per
running host the core plus NIDS consumes 14 of the 16 available vCPUs.

Stopping EC2 leaves disks, keys, endpoints and Traffic Mirroring provisioned.
Review the [Free plan runbook](free-plan.md) and AWS Billing credits before
extended sessions. The firewall staging change adds only HTTPS to the existing
S3 endpoint prefix list. It carries no additional fixed resource charge.
The verified encrypted plan had one addition and no changes or deletions.
Its digest is
`fc129b186f538cfeb7b446e8cc0eb450d4e43dcdc386a43f2844eda075c53f59`.

## Configure and verify sensors

With the same Ansible PATH, config and transfer bucket environment as in
[phase 2](phase-2-pilot.md), run these from the checkout:

```bash
rtk proxy ansible-playbook ansible/playbooks/phase3-nids.yml
rtk proxy ansible-playbook ansible/playbooks/fw-nips-ips.yml
```

The package inputs are kept under `.local/phase-3-nids` and
`.local/phase-2-linux/packages`. The sensor bundle contains Ubuntu Suricata
`1:7.0.3-1build3`, Zeek core `9.0.2-0` and package dependencies. A per-package
[manifest](../ansible/playbooks/files/phase3-packages.sha256) and checksums
in the playbooks pin that bundle, ET Open snapshot and offline Wazuh packages.
The pinned Zeek core build runs directly under systemd because it does not ship
`zeekctl`. Logs are `/var/log/secucorp-zeek/conn.log` and
`/var/log/suricata/eve.json`. The Wazuh NIDS agent sends both feeds over the
private network. The mirror target sees VXLAN on UDP 4789.

The firewall protects the same private range and persists a separate NFQUEUE
chain for inter-subnet DMZ HTTP. Broader protocol inspection is outside this
classroom configuration. Its `ips_mode` is `alert` by default. The persistent
queue uses bypass if Suricata is unavailable. A future OpenTofu replacement of
the firewall instance discards its local packages and IPS config. Rerun the
offline firewall play afterward.

To switch an already installed firewall, rerun the play with
`--tags ips_mode_config -e ips_mode=block` or
`--tags ips_mode_config -e ips_mode=alert`. Use the ordinary private path
`/secucorp-ips-check` from a different subnet to demonstrate the policy. Leave
the lab in alert mode after the test.

## Results

- OpenTofu formatting, validation and all five mocked tests passed. The
  saved firewall staging plan applied as written. A subsequent refresh plan
  reported no changes.
- Ansible finished both sensor plays with zero failures. Live Suricata
  validation loaded 22,390 local and ET Open rules with zero failures.
- A normal health check from `u3` to `s1` produced mirrored Suricata ICMP
  signature `9100001` and an inner connection in the Zeek JSON stream.
- Wazuh showed `secucorp-nids` active and contained at least 253 Suricata and
  10 Zeek records in its local JSON archive.
- The NFQUEUE canary received HTTP 404 with Suricata action `allowed`.
  In block mode it received no HTTP response and Suricata recorded `blocked`.
  The test restored alert mode.

## Detection verification and dashboard

`scripts/check-detections` lists the actual Wazuh Indexer hit count for each
requested rule and UTC interval. With no rule IDs it queries every custom rule
that has an ATT&CK mapping. Zero means no indexed match in that interval.
```bash
export LAB_ACCOUNT_ID="$(cat .local/account-id)"
rtk proxy ./scripts/check-detections 2026-12-23T00:00:00Z 2026-12-24T00:00:00Z 100110
```

That query returned one real indexed `100110` alert. Other rules have
definitions and indexer queries, but they still need evidence from the
owner's runs. The [Wazuh rule file](../detections/wazuh/rules/secucorp_rules.xml)
lists the event conditions and matching ATT&CK IDs. [Sigma](../detections/sigma/)
contains portable counterparts.
The manager validated and loaded upload rule `100602` and outbound volume
rule `100801`. Both matched isolated `wazuh-logtest` fixtures. Neither was
observed in the live indexer, and the fixtures did not generate network traffic.

## Wazuh investigation dashboards

From the repository root, run `make dashboard` and keep the terminal open.
Use the printed URL and sign in to Wazuh. If the login opens the Wazuh
home page, follow the printed URL again. Use the default **Global** tenant.
If port 8443 is already forwarding to the lab SIEM, reuse that tunnel.
For a different local port, run `DASHBOARD_PORT=18446 make dashboard`.

| View | What to use it for |
| --- | --- |
| [SOC overview](https://127.0.0.1:8443/app/dashboards#/view/secucorp-soc-overview) | Alert volume, monitored login outcomes, severity, events by host, source IPs, and a high-severity triage table. |
| [Identity and endpoint](https://127.0.0.1:8443/app/dashboards#/view/secucorp-soc-identity) | Authentication, account changes, endpoint alerts, and Windows logon sources. |
| [Network and web](https://127.0.0.1:8443/app/dashboards#/view/secucorp-soc-network) | Scan detections, web alerts, decoded source addresses, and sensor signatures. |
| [Kubernetes telemetry](https://127.0.0.1:8443/app/dashboards#/view/secucorp-soc-kubernetes) | Falco workload shells and Kubernetes Pod Security admission denials, with pod names and API audit IDs. |

Each view opens with the last 48 hours. Use the time picker for the
incident window, then expand a row in the alert table for event fields.
The reporting-agent count measures agents with an alert in the time
range. See Wazuh **Agents management** for connection status.
All views query the Wazuh alert index. IRIS cases and the evidence vault
are accessed from their own runbooks.

The dashboard bundle is
[`detections/dashboard/secucorp-soc.ndjson`](../detections/dashboard/secucorp-soc.ndjson).
To update it, edit the definitions in `scripts/build-soc-dashboards.py`,
regenerate the bundle, then import over the open SSM tunnel. Use the
dashboard CA fetched privately from
`/etc/wazuh-dashboard/certs/root-ca.pem`. The importer checks the AWS
account and reads the password from Parameter Store at runtime. The
Saved Objects UI also supports importing the bundle with overwrite enabled.

```bash
python3 scripts/build-soc-dashboards.py
.local/ansible-runtime/bin/python scripts/import-soc-dashboard.py \
  --ca .local/phase-7/dashboard-ca.pem
```

On 24 December 2026, the importer read back all four dashboards with
13, 9, 9, and 7 panel references. A live Chromium session over SSM
opened the views and loaded indexed alert counts and event rows.
The Kubernetes checks and rule IDs are in the
[Phase 6 runbook](phase-6.md#indexed-kubernetes-alerts).

Pending items include per-rule end-to-end validation beyond the scan, admin
notification delivery, forwarding firewall IPS alerts to Wazuh, and expansion
beyond the current Free plan cohort.
Capture no mock results or test credentials. Later phases still need their own
implementation and review.
