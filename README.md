# Cloud SOC Lab

A SIEM and digital-forensics lab on AWS, built with OpenTofu and Ansible, to practice incident detection, investigation and response, from the first alert to evidence and containment.

## Architecture

<img width="1486" height="741" alt="image" src="https://github.com/user-attachments/assets/dd729ed7-5731-4274-8416-be6a763d3eea" />


## What's inside

- **Network:** isolated VPC (172.16.0.0/16), no public inbound, access through AWS SSM Session Manager. An inline firewall/NIPS (nftables + Suricata) inspects traffic between subnets.
- **Victims:** Windows AD domain (srv-ad, u3), Linux workstations (u1, u2), a web server behind Nginx (s1) and more DMZ hosts (s2-s6).
- **Detection:** NIDS (Suricata + Zeek) fed by VPC Traffic Mirroring, and a Wazuh SIEM with 10+ rules mapped to MITRE ATT&CK, plus a SOC dashboard.
- **Response:** Shuffle (SOAR), DFIR-IRIS (cases) and MISP (threat intel). Human approval is required, and evidence is taken before isolation.
- **Forensics:** Velociraptor, Volatility 3, Plaso, Timesketch, Hayabusa, Chainsaw, Autopsy.
- **Evidence:** S3 vault with Object Lock, KMS encryption, SHA-256 hashes and chain of custody.
- **Attacker:** Kali host with Caldera and Atomic Red Team, isolated from the management tools.
- **Kubernetes target:** k3s with a weak demo app, Falco, audit logs, Kyverno, NetworkPolicies, Argo CD and Trivy.
- **Infrastructure as code:** OpenTofu with encrypted S3 state, and CI checks (Checkov, Trivy, gitleaks, tflint) on GitHub Actions.

## Docs

See `docs/` for the build log, architecture notes, cost plan and evidence.
