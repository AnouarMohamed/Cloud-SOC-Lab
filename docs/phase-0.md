# Phase 0 runbook and verification

## Workstation check (2026-12-23)

Working directory: `/home/anouar/secucorp-cloud-soc-work/Cloud-SOC-Lab`.
Branch: `phase-0-plan`. Original repository had one README and commit `97c181e`.

| Check run | Result |
|---|---|
| `cat /etc/fedora-release` | Fedora 43 |
| `command -v` for each required tool | tofu and session-manager-plugin missing |
| `tofu version` | command not found |
| `aws --version` | AWS CLI v2, 2.36.44 |
| `session-manager-plugin --version` | command not found |
| `ansible --version` | ansible-core 2.21.4; Python 3.14.10 |
| `docker --version` | 29.10.1; daemon functionality NOT checked |
| `git --version` | 2.56.1 |
| `jq --version` | 1.8.1 |
| `aws sts get-caller-identity --no-cli-pager` | Sandbox endpoint connection failed |
| Retry outside sandbox with `--region eu-west-3` | Session expired; AWS requests `aws login` |
| `git clone https://github.com/AnouarMohamed/Cloud-SOC-Lab.git …` | Sandbox DNS failed; outside-sandbox retry succeeded |
| GitHub repository metadata read | Repository accessible; push permission reported |

Commands executed through `rtk` per workstation instructions, except the initial
read of those instructions. No AWS account IDs or credentials recorded here.

## Missing tool installation commands

These commands are provided for installation, **not run in phase 0**. Do not
silently substitute a different release if the selected one is unavailable.

Fedora OpenTofu package (verify the selected version is available first):

```bash
rtk proxy dnf list --showduplicates opentofu
rtk proxy sudo dnf install opentofu-1.13.13
rtk proxy tofu version
```

If Fedora has not packaged 1.13.13, use the official standalone installer after
reading it, select `--opentofu-version 1.13.13`, retain signature verification,
and inspect its `--help` before executing. Do not use `--skip-verify`.
References: [Fedora installation](https://opentofu.org/docs/intro/install/fedora/),
[standalone and verification](https://opentofu.org/docs/intro/install/standalone/).

AWS SSM plugin, x86_64 versioned artifact:

```bash
rtk proxy curl --fail --location --proto '=https' --tlsv1.2 \
  https://s3.amazonaws.com/session-manager-downloads/plugin/1.2.835.0/linux_64bit/session-manager-plugin.rpm \
  --output /tmp/secucorp-session-manager-plugin-1.2.835.0.rpm
rtk proxy rpm -qip /tmp/secucorp-session-manager-plugin-1.2.835.0.rpm
rtk proxy sudo dnf install /tmp/secucorp-session-manager-plugin-1.2.835.0.rpm
rtk proxy session-manager-plugin --version
```

Stop if artifact metadata does not match 1.2.835.0/x86_64. Follow AWS signature
verification procedure before installation. Artifact download/signature and
Fedora availability remain untested. [AWS RPM procedure](https://docs.aws.amazon.com/systems-manager/latest/userguide/install-plugin-linux.html),
[release history](https://docs.aws.amazon.com/systems-manager/latest/userguide/plugin-version-history.html).

## Restore AWS access and finish preflight

Owner completes interactive sign-in locally; never paste credentials into chat:

```bash
rtk proxy aws login
rtk proxy aws sts get-caller-identity --region eu-west-3 --no-cli-pager
```

After login, read the EC2 Standard On-Demand quota, available AZs, AMI metadata
and tagged lab instances. Check credit balance/expiry in Billing console and
subscribe to official Kali when phase 4 approaches. Do not launch it manually.

Phase 0 has no `tofu init/validate/test` result because no infrastructure code or
OpenTofu binary exists yet. No Ansible deployment, Docker daemon check, AWS
plan/apply/destroy, SSM session, detection, acquisition or browser demo was run.

## Review and next phase

Local checks run before commit:

- `git diff --cached --check`: passed.
- `make help`: passed; reports documentation-only status.
- `make start`, `make stop`, `make kill-switch`: each returned nonzero with an
  explicit unavailable message; no AWS operation attempted.
- Python check of local Markdown links: passed.
- `git check-ignore` for external scripts, screenshots, tfvars and plans: passed.
- Staged file-list check: no external scripts or state/plan/key artifacts staged.

These are documentation/scaffold checks, not deployment or security-scan results.

Review plan.md, especially costs and decisions. Phase approval authorizes phase-1
implementation; it does not approve any future saved infrastructure plan.
The seed KMS creation design was selected by the owner, but no key was created.
The public repository must never receive login output, credentials, plans,
state, external attack scripts or raw evidence.

At this phase boundary, **this session created no instances**. Existing account
resources are unknown because authentication failed. There is nothing from this
session to stop. `make stop` is intentionally unavailable until implemented.
