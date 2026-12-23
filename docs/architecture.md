# SecuCorp architecture

The original Excalidraw sketch shows the network, two sources of detection
telemetry, and the handoff from an alert to evidence collection. This diagram
maps those roles onto the AWS deployment. All lab hosts, including the exercise
host in the fake-internet subnet, sit inside the same `172.16.0.0/16` VPC.
Operators reach private services through Session Manager and port forwarding.

```mermaid
flowchart LR
  Operator -->|Session Manager| Endpoints[SSM private endpoints]
  subgraph VPC[SecuCorp VPC]
    Endpoints --> FW[fw-nips]
    Users[Users subnet] <-->|Routed traffic| FW
    AD[AD server subnet] <-->|Routed traffic| FW
    Exercise[Fake-internet subnet] <-->|Routed lab traffic| FW
    FW <-->|Routed traffic| DMZ[DMZ servers s1–s6]
    DMZ -.->|Mirrored packets| NIDS[Suricata and Zeek]
    Users -.->|u3 mirrored packets| NIDS
    AD -.->|Mirrored packets| NIDS
    DMZ -->|ICMP and connection logs| Wazuh[Wazuh SIEM]
    NIDS -->|Sensor events| Wazuh
    Wazuh -->|Notification| Admin[Administrator]
    Wazuh -->|Correlated alert| Shuffle[Shuffle]
    Shuffle --> IRIS[DFIR-IRIS case]
    Shuffle --> MISP[MISP enrichment]
    Shuffle --> Approval{Human approval}
    Approval --> Acquisition[Memory and disk acquisition]
    Acquisition --> Verify[Verify stored evidence and SHA-256]
    Verify -->|After verification| Isolation[Isolate affected host]
  end
  Verify --> Vault[S3 evidence vault with Object Lock]
```

AWS subnet route tables take the place of the core switch. The firewall and
inline NIPS share the `fw-nips` host. Traffic Mirroring takes the place of the
DMZ switch's mirror port and copies packets directly from source ENIs to the
Suricata and Zeek host. DMZ hosts also log ICMP locally so Wazuh can correlate
events from several destinations.

The sketch's Internet segment maps to the private fake-internet subnet
(`172.16.66.0/24`). The exercise host and C2 share that subnet, and operators
reach the lab through SSM. Shuffle opens a DFIR-IRIS case and waits for human
approval. After approval, memory and disk evidence is acquired, stored and
verified before the affected host is isolated.

The Phase 2 pilot deployed `fw-nips`, `siem`, and DMZ host `s1`.
The [pilot runbook](phase-2-pilot.md) records the verified path from a real
ICMP probe through the DMZ host log to the Wazuh manager archive. The
[Windows rollout](phase-2-windows.md) added `srv-ad` and `u3` and verified
Windows telemetry. The [Linux and web rollout](phase-2-linux.md) added
`u1`, `u2`, `s2`, and a private Nginx health endpoint on `s1`.
The full topology and response workflow are tracked in [progress](progress.md).
