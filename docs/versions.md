# Version register

Research date: 2026-12-23. These are planning pins, not installed/deployment claims.
Resolve and verify artifacts before their implementation phase. Never deploy a
floating tag or guessed checksum. Recheck security advisories at each phase.

| Component | Selected version / policy | Official reference |
|---|---|---|
| OpenTofu | 1.13.13; exact required_version | https://github.com/opentofu/opentofu/releases/tag/v1.13.13 |
| AWS provider | hashicorp/aws 6.75.0; exact constraint and committed lockfile | https://github.com/hashicorp/terraform-provider-aws/releases/tag/v6.75.0 |
| SSM plugin | 1.2.835.0 | https://github.com/aws/session-manager-plugin/releases/tag/1.2.835.0 |
| Ansible amazon.aws | 12.1.0 | https://docs.ansible.com/projects/ansible/latest/collections/amazon/aws/aws_ssm_connection.html |
| Wazuh | 4.14.12; manager/indexer/dashboard/agents compatible 4.14 line, no 5.0 prereleases | https://documentation.wazuh.com/current/release-notes/index.html |
| K3s | v1.36.8+k3s1; amd64 binary and matching air-gap archive checked against the official release | https://github.com/k3s-io/k3s/releases/tag/v1.36.8%2Bk3s1 |
| Phase 6 workload | NGINX Unprivileged 1.30.6-alpine; Linux amd64 manifest digest pinned in the workload | https://github.com/nginx/docker-nginx-unprivileged |
| Falco | 0.45.2 with bundled container plugin 0.7.6 and modern eBPF; Linux amd64 OCI manifest and extracted files pinned | https://github.com/falcosecurity/falco/releases/tag/0.45.2 |
| ATT&CK | v19, archive minor version and STIX digest when rules are implemented | https://attack.mitre.org/resources/updates/updates-april-2026/ |
| Ubuntu | Server 24.04 amd64, resolved regional AMI pinned after authenticated lookup | https://ubuntu.com/aws/docs/aws-how-to/instances/find-ubuntu-images/ |
| Windows | Server 2022 full base, resolved regional AMI pinned after authenticated lookup | https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/finding-an-ami-parameter-store.html |
| Kali | Official Marketplace image, explicit owner/product/version filters; subscription required | https://www.kali.org/docs/cloud/aws/ |
| Infrastructure modules | Local modules only, versioned with repository commit; no floating external module dependency | This repository |

GHCR release pins verified on 2026-12-24:

| Component | Verified pin | Source |
|---|---|---|
| Operator toolbox Python | `3.14.11-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0` | Official Docker Library Python registry manifests |
| Toolbox SDK and dependencies | Eight exact wheels with PyPI-verified SHA-256, including boto3/botocore `1.45.8` and awscrt `0.38.3` | [Hash lock](../packaging/requirements.lock), official PyPI release metadata |
| SecuCorp OCI packages | Nine public `v0.1.0` images, verified anonymously by digest | [Release index](releases/v0.1.0.json) |

Ubuntu discovery parameter:
`/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id`.
Windows discovery uses the public `/aws/service/ami-windows-latest` hierarchy.
Record AMI ID, owner, name, creation date and parameter version for each region;
freeze those results in a reviewed image manifest. A moving SSM `current` value
is discovery, not an immutable image pin. No AMI IDs have been resolved yet.

Observed workstation versions (not independently validated release selections):
AWS CLI 2.36.44, ansible-core 2.21.4, Docker 29.10.1, Git 2.56.1, jq 1.8.1.
Fedora 43, x86_64. No changes made to installed tools in phase 0.

The phase 1 Paris AMI is `ami-04d8983ffbc0a7d1b`, publisher `099720109477`,
Canonical parameter version 90. Its live guest reported nftables
`1.0.9-1ubuntu0.2` and SSM Agent `3.3.4793.0` at snap revision `13349`.
The AMI determines the initial agent revision. Snap updates can change it.

Pending exact pins, required before implementation:

- CI: tflint, Checkov, Trivy, gitleaks, ansible-lint and additional actions
  (full commit SHAs). Validate the
  existing ansible-core release against collection and Python requirements.
- Phase 2: Docker Engine/Compose, Nginx, DVWA and DB image digests, auditd,
  Sysmon executable and community configuration commit, Windows collections.
- Phase 3: Suricata/NFQUEUE, Zeek, ET Open rules snapshot/hash, Sigma schema/tooling.
- Phase 4: Caldera, Atomic Red Team, Volatility 3, Plaso, Timesketch, Hayabusa,
  Chainsaw, Sleuth Kit, Autopsy and memory acquisition tool/driver.
- Phase 5: Shuffle, DFIR-IRIS, MISP, Velociraptor and dependencies, Grafana,
  Prometheus. Pin complete Compose stacks including databases/search engines.
- Phase 6 follow-up: Argo CD, Kyverno, Trivy Operator and their
  charts/images. The initial K3s air-gap bundle pins the bundled CNI.
- Phase 7: Playwright and bundled browser revision.

Unresolved pins are explicit phase-entry blockers, not permission to use latest.
This phase does not claim a complete software lockfile.
