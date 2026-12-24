# Phase 7 capture index

For the later working Wazuh dashboards and IRIS case views, see the
[24 December report captures](report-2026-12-24/README.md) and the
[illustrated lab report](../../lab-report.md).

Recording order is shown below. UTC times refer to screenshot creation. The browser views were captured with local Playwright and terminal views from a running VTE window. Each terminal ran the named live check. The PNGs retain private lab network addresses.

| Captured (UTC) | Screenshot | Visible evidence |
|---|---|---|
| 2026-12-24 04:24:55 | [01-roster.png](pack/01-roster.png) | AWS CLI preflight. Free plan active with credits, eight hosts running, two spares stopped and 16/16 vCPUs. |
| 2026-12-24 04:25:23 | [02-core.png](pack/02-core.png) | Core check. Six private hosts online in SSM, Windows domain trust passed, private DMZ HTTP 200 and matching Wazuh telemetry. |
| 2026-12-24 04:25:52 | [03-mirrors.png](pack/03-mirrors.png) | EC2 Traffic Mirroring. Four distinct source interfaces have sessions targeting the NIDS interface. This is configuration evidence. |
| 2026-12-24 04:26:51 | [04-index.png](pack/04-index.png) | Live indexer query. Event timestamp, rule ID and description for the historical cross-host DMZ alert. |
| 2026-12-24 04:26:59 | [04-wazuh.png](pack/04-wazuh.png) | Wazuh Discover. One hit for rule 100110 between 22:59 and 23:03 UTC on 23 December. Event occurred at 23:01:06.186 UTC. |
| 2026-12-24 04:25:11 | [05-iris-link.png](pack/05-iris-link.png) | IRIS alert filter 1. The merged-case menu opens case 2. The internal alert UUID is masked. |
| 2026-12-24 04:25:14 | [06-iris-case.png](pack/06-iris-case.png) | IRIS case 2 summary with one related alert and the link back to alert 1. |
| 2026-12-24 04:25:57 | [07-evidence.png](pack/07-evidence.png) | Case 2 read-only gate passed against existing AWS evidence and receipts. Acquisition was not repeated. |
| 2026-12-24 04:27:13 | [08-kubernetes.png](pack/08-kubernetes.png) | Private HTTP 200, blocked pod metadata access, Restricted admission rejection and matching Wazuh audit event. |
| 2026-12-24 04:27:34 | [09-falco.png](pack/09-falco.png) | Falco detected the benign workload shell and Wazuh archived the same runtime event. |

The owner kept `u3` connected. Containment and rollback were deferred.

The saved Wazuh dashboard panel timed out. Use the Discover screenshot for the alert.
