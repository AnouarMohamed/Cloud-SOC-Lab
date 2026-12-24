# Phase 7 demo handoff

Record the verified workflow on the existing Free-plan lab. The owner
records the video and runs any later exercise. Use the saved captures
and rerun the benign checks for live screen segments.

## Resume the existing lab

From the repository root:

```bash
scripts/start-demo-lab --check
scripts/start-demo-lab
```

Use the existing Paris deployment, private Phase 6 inputs, authenticated AWS CLI,
and pinned local IRIS Compose containers and volumes from Phase 5. The script
checks the account, active Free plan and credits, roster, effective subnet
routes and projected regional vCPU usage before issuing any start request.
It starts missing core hosts, waits for core health, then resumes NIDS and
Kubernetes. It starts existing IRIS containers and checks local HTTPS,
Kubernetes and Falco. After a failed stage, fix the reported condition and
rerun. Keep both spare clients stopped.

On 24 December both live runs found all eight hosts running, with zero
instances to start. Both completed the core, IRIS, Kubernetes and Falco
checks. Cold startup after a full shutdown remains untested.

## Silent recording checklist

Use the [UTC capture index](evidence/screenshots/README.md) in order.
The [original screenshot pack](evidence/screenshots/pack/) contains ten reviewed PNGs.
The later [SIEM and IRIS capture set](evidence/screenshots/report-2026-12-24/README.md)
shows the working investigation dashboards, Kubernetes alert details and case
links. Use the [illustrated lab report](lab-report.md) for the complete narrative.

1. Show the active Free plan, eight running hosts, two stopped spares and
   16 of 16 projected Paris vCPUs.
2. Show the core check, Windows secure channel, private HTTP 200 and
   Wazuh archive matches. Follow with the EC2 mirror configuration for NIDS.
3. Show rule 100110 with its event timestamp and description. Follow alert
   1 into IRIS case 2 and show the case summary and read-only evidence gate.
   Keep the owner’s decision on screen as a caption: **u3 stayed connected.
   Containment and rollback were deferred.**
4. Show private Kubernetes HTTP, blocked metadata, the admission rejection
   and its audit archive match. Finish with Falco and its matching runtime
   record in Wazuh.

Keep login screens, private inputs, approval and raw artifacts off camera.
The [Phase 5 case procedure](phase-5.md#resume-case-2) documents the
read-only gate against existing receipts.

## Gaps in the recording

- Containment and rollback were deferred by the owner. The capture
  covers the verified acquisition and evidence gate.
- Automated SOAR notifications, MISP enrichment and managed collection
  are separate integration work.
- Other Wazuh detection rules still need live evidence from owner-run
  exercises. Show the verified scan result for this recording.
- The initial capture timed out on the saved dashboard. The later SIEM and
  IRIS capture set verifies all four investigation dashboards rendering live
  data. The original Discover and indexer captures remain evidence for the
  historical rule 100110 event.
