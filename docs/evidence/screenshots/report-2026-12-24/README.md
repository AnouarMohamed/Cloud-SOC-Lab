# Live SIEM and IRIS captures

Captured from the running Wazuh and local DFIR-IRIS services on 24 December 2026 using Chromium/Playwright. Every PNG was visually reviewed. These are application screenshots, with no generated charts or inserted event records.

All times below are UTC. Wazuh uses its saved **Last 48 hours** range. Capture times differ, so live counters can change between views. Historical reporting-agent counts can include stopped clients. Private lab addresses are retained.

Two alert UUID labels in `iris-linked-alert.png` are masked in black at capture. Login screens, credentials, private receipts and raw acquired evidence are excluded.

| Captured (UTC) | Screenshot | Visible evidence |
|---|---|---|
| 2026-12-24 09:34:04 | [wazuh-overview.png](wazuh-overview.png) | SOC totals: 6,711 indexed alerts, 29 at level 10 or higher, nine historical reporting agents and a timeline. |
| 2026-12-24 09:34:11 | [wazuh-identity.png](wazuh-identity.png) | Authentication and endpoint view. Zero failed-authentication matches are retained honestly; the Windows source-address field contains data. |
| 2026-12-24 09:34:17 | [wazuh-network.png](wazuh-network.png) | Network overview: 92 indexed alerts in scope, eight correlated scan matches, source addresses and sensor detections. |
| 2026-12-24 09:34:23 | [wazuh-kubernetes.png](wazuh-kubernetes.png) | Three indexed Kubernetes alerts: two Falco shell detections and one Pod Security admission denial. |
| 2026-12-24 09:34:31 | [iris-original-case.png](iris-original-case.png) | Original case 2, one related alert, alert 1 link and the human review step. Its initial escalation text is historical; approved acquisition is documented in the case runbook. |
| 2026-12-24 09:34:35 | [iris-validation-case.png](iris-validation-case.png) | Case 3 explicitly identifies benign ICMP health-check validation and grants no response authorization. |
| 2026-12-24 09:36:03 | [wazuh-overview-details.png](wazuh-overview-details.png) | Severity and agent breakdowns, plus the high-severity queue with the real 09:08:10 rule 100110 alert. |
| 2026-12-24 09:37:30 | [wazuh-network-details.png](wazuh-network-details.png) | Destination packet telemetry, mirrored Suricata observations and the correlated rule 100110 event at 09:08:10 UTC. |
| 2026-12-24 09:37:35 | [wazuh-kubernetes-details.png](wazuh-kubernetes-details.png) | Falco rule 100900 rows and admission rule 100901, including namespace, HTTP 403 and audit ID. |
| 2026-12-24 09:37:39 | [iris-linked-alert.png](iris-linked-alert.png) | Both imported Wazuh alerts and their links to cases 2 and 3. Two internal alert UUID labels are masked. |

The [manifest](manifest.json) records SHA-256 for the exact published image bytes. The owner-supplied architecture sketch is included separately in the [lab report](../../../lab-report.md).

The [earlier capture set](../README.md) documents private inventory, mirroring configuration, the evidence gate and terminal checks. The report session also reran the read-only case 2 evidence gate successfully. Acquisition was not repeated.

**Scope:** case 2 remains the acquisition pilot. Case 3 is benign validation. Containment and rollback are deferred, and Shuffle/MISP orchestration remains open.
