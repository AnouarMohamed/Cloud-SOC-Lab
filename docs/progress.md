# Progress / session handoff

Updated: 2026-12-23. Current phase: **0 — documentation prepared for review**.

## Done

- Created isolated clone at `/home/anouar/secucorp-cloud-soc-work/Cloud-SOC-Lab`.
- Working branch `phase-0-plan`, based on `97c181e`.
- Checked Fedora and requested tool versions; recorded actual results in phase-0.md.
- Retried STS outside sandbox: session expired, owner intends to log in.
- Reviewed official OpenTofu/AWS/Wazuh/Ubuntu/Kali/Ansible/ATT&CK documentation.
- Wrote plan with topology, quotas, cost assumptions, risks and phase acceptance.
- Recorded initial version decisions and explicit unresolved future pins.
- Created requested directory scaffold; ignored external attack code and evidence.
- Local checks passed: staged whitespace, Markdown links, ignored artifacts,
  help target and fail-closed placeholders. No deployment tests claimed.
- Owner selections: dedicated seed KMS key; attacker SSM-only transfer; 32 GiB SOC.
- Owner reports ~$70 credits. Recommend $50 budget, 22:00 Africa/Casablanca stop,
  short sessions, review residual charges and teardown before credits expire.

## Next

1. Stop after phase 0 for owner review.
2. After owner login, repeat STS; read actual quotas, credits/pricing/AMI metadata.
3. Obtain private notification email, confirm SNS subscription when created.
4. Install missing tools at verified pins; resolve phase-1 CI/tool package pins.
5. Implement phase 1 only. Seed KMS design is authorized; no key yet exists.
6. Before any apply/destroy, save encrypted plan, summarize changes/cost, wait
   for `approve`, apply exactly that plan. No auto-apply.

## Open problems / untested

- tofu and session-manager-plugin missing; documented install commands unexecuted.
- AWS authentication expired; account identity/region capacity/quotas unknown.
- Credit amount/expiry and service eligibility unverified. Provisional costs
  need AWS Paris quotes before deployment; $70 is a short-exercise budget.
- Notification email and optional agent_api_host unset; model proxy stays off.
- Most later-phase tool pins and every AMI/digest remain unresolved.
- No infrastructure, firewall, SSM, workload, detections, SOAR, evidence pipeline,
  Kubernetes or demo has been executed. Directory placeholders are not software.
- No instances created here; cannot assert whether unrelated instances run.
- Stop/start/kill-switch targets deliberately fail until implemented in phase 1/4.

## Working rules to preserve

Use OpenTofu only. No internet inbound/SSH/RDP. No secrets in git, user_data or
outputs. Require IMDSv2/encrypted disks/minimal roles. Egress off by default.
User supplies attack code; never write/change/extend it. External scripts ignored.
Verify scope/egress before execution; network enforcement is the actual boundary.
Human approval + memory/disk acquisition + verified evidence precede isolation.
Only real screenshots/events. Keep this file updated and stop at each phase.
