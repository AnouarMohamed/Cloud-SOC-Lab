#  Cloud SOC Lab

 incident-response lab on AWS, built with OpenTofu and Ansible.

**Status: phase 1. State store deployed. Network and firewall plan awaiting approval.**

- [Implementation plan, costs, decisions and risks](docs/plan.md)
- [Progress and session handoff](docs/progress.md)
- [Phase 0 verification and workstation runbook](docs/phase-0.md)
- [Phase 1 bootstrap, network and operations runbook](docs/phase-1.md)
- [Version decisions](docs/versions.md)

Default region: `eu-west-3`. Access: SSM only. Egress: off by default.
Each infrastructure apply or destroy requires a saved encrypted plan, change/cost
summary and the owner's explicit `approve`; only that exact plan may be applied.

The owner supplies and runs attack scripts. External scripts stay in ignored
`simulations/external/`; this repository will provide defensive detection checks
and scope controls, not attack code. Each phase stops for owner review.

Directories for later phases are placeholders, not working implementations.
