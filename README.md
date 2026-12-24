#  Cloud SOC Lab

An incident-response lab on AWS, built with OpenTofu and Ansible.

**Status: private Windows/Linux telemetry, network sensors, evidence storage,
and a Kubernetes pilot are deployed in Paris. DFIR-IRIS runs locally.**

Start with the **[illustrated lab report](docs/lab-report.md)** or
**[download the PDF](docs/lab-report.pdf)** for the architecture, real SIEM and
IRIS screenshots, verified results and remaining work.

- [Implementation plan, costs, decisions and risks](docs/plan.md)
- [Architecture and evidence flow](docs/architecture.md)
- [Progress and session handoff](docs/progress.md)
- [Phase 0 verification and workstation runbook](docs/phase-0.md)
- [Phase 1 bootstrap, network and operations runbook](docs/phase-1.md)
- [Phase 3 sensors and detection runbook](docs/phase-3.md)
- [Wazuh SOC and Kubernetes dashboards](docs/phase-3.md#wazuh-investigation-dashboards)
- [Phase 4 evidence vault and custody runbook](docs/phase-4.md)
- [Phase 5 cases, evidence and response approval](docs/phase-5.md)
- [Phase 6 private Kubernetes and Falco pilot](docs/phase-6.md)
- [Phase 7 startup and recording checklist](docs/phase-7.md)
- [Live SIEM and IRIS screenshot index](docs/evidence/screenshots/report-2026-12-24/README.md)
- [GHCR packages, toolbox and versioned source bundles](docs/packages.md)
- [Download release v0.1.0](https://github.com/AnouarMohamed/Cloud-SOC-Lab/releases/tag/v0.1.0)
- [Version decisions](docs/versions.md)

Default region: `eu-west-3`. Access: SSM only. Egress: off by default.
Review each encrypted infrastructure plan and its costs before applying the
exact saved file. Incident response still requires human approval before acquisition.

The owner supplies and runs attack scripts. External scripts stay in ignored
`simulations/external/`; this repository will provide defensive detection checks
and scope controls, not attack code. Each phase stops for owner review.

The report identifies the deployed subset of the original architecture.
Containment remains deferred; Shuffle, MISP and the full forensic stack
still need integration and testing.
