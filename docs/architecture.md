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
    Wazuh -->|Correlated alert| Shuffle[Shuffle]
    Shuffle --> IRIS[DFIR-IRIS case]
    Shuffle --> Approval{Human approval}
    Approval --> Acquisition[Memory and disk acquisition]
    Acquisition --> Verify[Verify stored evidence and SHA-256]
    Verify -->|After verification| Isolation[Isolate affected host]
  end
  Verify --> Vault[S3 evidence vault with Object Lock]
```

AWS subnet route tables take the place of the core switch. Traffic Mirroring
copies packets directly from source ENIs to the NIDS target. DMZ hosts also log
ICMP locally so Wazuh can correlate events from several destinations. The sketch
is a design reference. See the phase runbooks for what has been deployed and
verified.
