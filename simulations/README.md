# Owner-run exercises

Place your files in `external/` (gitignored). Do not commit them or their output.
This repository will not write, modify or extend attack code.

Phase 4 will add the SSM-native transfer/runbook, UTC start/end record, network
scope verification and kill-switch. No execution wrapper exists in phase 0.
Every exercise must target only 172.16.0.0/16 with `lab_egress=false`; access to
protected management/evidence remains forbidden. Model API exception, if enabled,
uses only the controlled firewall proxy while `lab_egress` remains false.

Detection checks will query the indexer after your run; no simulation is claimed
to have happened. Do not run exercises until phase-4 isolation checks pass.
