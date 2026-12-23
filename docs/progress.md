# Progress / session handoff

Updated: 2026-12-23. Current phase: **1 — bootstrap complete, lab plan awaiting approval**.

Phase 1 is on `main`. The default AWS profile authenticated.
Paris Standard On-Demand quota is 16 vCPUs. Installed the two signed tools in
the checkout and created the rotation-enabled bootstrap seed KMS key. Saved
`.local/bootstrap.tfplan` (6 adds, 0 changes, 0 destroys), SHA-256
`2ee582b5539fb919d2e6956233bae6da71f1dcf79af27e5803e327f0527603da`.
The approved bootstrap plan applied exactly as saved and added six resources.
S3 versioning, KMS encryption, all four public-access blocks and nonpublic
policy status were verified. The two KMS keys cost about $2/month plus usage.
No EC2 instances are running in this lab.

The lab S3 backend initialized successfully. The encrypted `.local/lab.tfplan`
adds 72 resources with no changes or deletions. Its SHA-256 is
`65462f1dad2bdc648e389c02375ada77aa90593b3ef669bf2719c7810caa0f47`.
After a separate `approve` reply, verify the digest and apply this saved plan.
The estimated baseline is $54.38/month running or $19.92/month stopped, plus
usage and tax. See [phase 1](phase-1.md) for the deployment and live checks.

Phase 1 code covers private networking, the Ubuntu middlebox, SSM endpoints,
account budget, nightly stop and manual power controls. The GitHub workflow
checks OpenTofu formatting, validation and mocked network plans without AWS
credentials. OIDC and the rest of the scanners and Ansible checks remain to be
wired. Live SSM, guest firewall/NAT, budget delivery and schedule are untested.

## Phase 0 handoff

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
