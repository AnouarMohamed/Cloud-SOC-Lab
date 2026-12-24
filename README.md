#  Cloud SOC Lab

 incident-response lab on AWS, built with OpenTofu and Ansible.

**Status: private telemetry and Phase 3 sensors are deployed in Paris.**

- [Implementation plan, costs, decisions and risks](docs/plan.md)
- [Architecture and evidence flow](docs/architecture.md)
- [Progress and session handoff](docs/progress.md)
- [Phase 0 verification and workstation runbook](docs/phase-0.md)
- [Phase 1 bootstrap, network and operations runbook](docs/phase-1.md)
- [Phase 3 sensors and detection runbook](docs/phase-3.md)
- [Wazuh SOC and Kubernetes dashboards](docs/phase-3.md#wazuh-investigation-dashboards)
- [Phase 4 evidence vault and custody runbook](docs/phase-4.md)
- [Version decisions](docs/versions.md)

Default region: `eu-west-3`. Access: SSM only. Egress: off by default.
Review each encrypted infrastructure plan and its costs before applying the
exact saved file. Incident response still requires human approval before acquisition.

The owner supplies and runs attack scripts. External scripts stay in ignored
`simulations/external/`; this repository will provide defensive detection checks
and scope controls, not attack code. Each phase stops for owner review.

Directories for later phases are placeholders, not working implementations.
