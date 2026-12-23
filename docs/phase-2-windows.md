# Phase 2 Windows hosts

This rollout adds `srv-ad` at `172.16.30.10` and `u3` at `172.16.10.13`.
Both use `m7i-flex.large` on the existing AWS Free account plan and have
40 GiB encrypted gp3 disks. The five lab instances would use 10 of the
16 Standard On-Demand vCPUs available in Paris. The Windows image was
verified through the AWS public parameter
`/aws/service/ami-windows-latest/Windows_Server-2022-English-Full-Base`.
Paris returned revision 75, `ami-0a3a406f4b4e292f6`, and EC2 reports that
this Amazon-owned image is Free Tier eligible. The plan pins that image ID.

The instances use the existing SSM-only role, private endpoints, and
nightly stop schedule. They require IMDSv2 and have no public IPs or
inbound RDP rules. Only `u3` can reach the domain service ports on
`srv-ad`. Wazuh enrollment and data ports on the SIEM are open to each new
host's private IP. [Active Directory firewall requirements](https://learn.microsoft.com/en-us/troubleshoot/windows-server/identity/config-firewall-for-ad-domains-and-trusts)

## Saved plan

The 2026-12-23 plan adds 25 resources, updates two resources, and
destroys zero. The updates are to the nightly stop schedule and its
role policy. Internet egress stays off. AWS Price List gives
`$0.19912/hour` per Windows instance and `$0.0928/GiB-month` for gp3
in Paris. Both instances add `$0.39824/hour` while running and
`$7.42/month` for disks. The added 730-hour list-price cost is about
`$298.14` before credits, metered usage, and tax. Set lab hours with
the available credits in mind.

The encrypted plan and private inputs are under `.local/phase-2-windows/`.
Plan SHA-256 is
`d0b409891574fc8bae304954ea0773292cf1a42c04838a4dfb211c45acb12632`.
Verify the digest and current AWS account before using it. Apply this
exact plan only after the owner replies `approve` to its review. If the
plan becomes stale, regenerate it and get approval for the new plan.

The owner approved this plan and it applied successfully on 2026-12-23.
The follow-up plan with the same inputs returned no changes. Use
`.local/phase-2-windows/lab.tfvars.json` as the current egress-off input.
The older pilot inputs omit the Windows hosts.

## Verification after apply

1. Query EC2 for both names and verify instance type, private IP,
   IMDSv2, encrypted root volume and absence of a public address.
2. Wait until both instance IDs report `Online` in Systems Manager.
   Use SSM to verify the OS version, then check that the Ansible
   dynamic inventory lists them under `phase2_windows`.
3. Confirm the nightly stop schedule includes both IDs.
4. Provision `secucorp.lab` and join `u3`. Verify DNS, domain membership,
   and Windows telemetry in Wazuh.

EC2 confirmed both addresses, the approved instance type, two encrypted
40 GiB gp3 disks, IMDSv2, and no public addresses. Systems Manager
reported both instances online with Windows Server 2022 Datacenter build
20348. A read-only Ansible PowerShell command succeeded on both over SSM.
The enabled scheduler target includes both IDs and runs at 22:00
Africa/Casablanca. OpenTofu format and validation passed along with three
mocked network and Windows checks.

## Windows logging

Both Wazuh 4.14.12 agents and Sysmon 15.31 were installed over the
private SSM and S3 paths. The playbook checks the vendor signatures
and pins the package, binary and SwiftOnSecurity config hashes. The
config is pinned to
`1836897f12fbd6a0a473665ef6abc34a6b497e31`.
[Sysmon documentation](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon)

With the controller environment from the [pilot runbook](phase-2-pilot.md):

```bash
rtk proxy ansible-galaxy collection install -r ansible/requirements.yml \
  -p "$PWD/.local/collections"
export SECUCORP_WAZUH_WINDOWS_MSI="$PWD/.local/phase-2-windows/wazuh-agent-4.14.12-1.msi"
export SECUCORP_SYSMON_DIR="$PWD/.local/phase-2-windows"
rtk proxy ansible-playbook --syntax-check ansible/playbooks/windows-telemetry.yml
rtk proxy ansible-playbook ansible/playbooks/windows-telemetry.yml
```

Download the MSI from the Wazuh 4.x Windows package path. Extract
`sysmon64.exe` from the Microsoft Sysmon ZIP as `Sysmon64.exe` and
retrieve `sysmonconfig-export.xml` from the pinned commit. Place both
files in `SECUCORP_SYSMON_DIR`. If packages are already installed, use
`--skip-tags wazuh_packages` to avoid retransferring the MSI.

For the live check, use `AWS-RunPowerShellScript` on both Windows hosts
to run `Write-Output <unique-marker>` and `cmd.exe /c echo <unique-marker>`.
Query `/var/ossec/logs/archives/archives.json` on the manager for that
marker and each agent name. The 2026-12-23 check found PowerShell event
4104 and Sysmon event 1 for both `secucorp-srv-ad` and `secucorp-u3`.
The check read manager archives and did not query the indexer.

## Active Directory

Use the same controller Ansible environment to run these playbooks in order:

```bash
rtk proxy ansible-playbook ansible/playbooks/windows-domain-controller.yml
rtk proxy ansible-playbook ansible/playbooks/windows-domain-join.yml
rtk proxy ansible-playbook ansible/playbooks/windows-domain-users.yml
```

The domain playbooks use SSM Run Command for Windows role changes and
reboots. SSM can resume a script after reboot when it returns exit code
3010. A Session Manager shell stalled during the initial Windows reboot.
Run Command completed the promotion and the subsequent DNS check.
[Systems Manager reboot behavior](https://docs.aws.amazon.com/systems-manager/latest/userguide/send-commands-reboot.html)

The DSRM password and synthetic user passwords are stored as SecureStrings
under `/secucorp/ad/`. The controller seals each password to a short-lived
host certificate. The workstation joins using an encrypted offline join
package so it does not receive a domain administrator credential. The
playbooks remove the temporary private keys and offline join files.
[Microsoft offline domain join](https://learn.microsoft.com/windows-server/remote/remote-access/directaccess/directaccess-offline-domain-join)

Live checks confirmed that `srv-ad.secucorp.lab` served the domain controller
SRV record and resolved the SSM endpoint through the VPC DNS forwarder.
The workstation joined as `PC-USER.secucorp.lab`. Its DNS query for the DC
record succeeded and `Test-ComputerSecureChannel` passed. The controller
playbook passed a second run with zero changes.
The lab user play verified enabled `alex.analyst` and `sam.employee` accounts
with membership in `Lab Analysts` and `Lab Employees`, respectively.
From `PC-USER`, a successful credential check used .NET
`PrincipalContext.ValidateCredentials` against `srv-ad.secucorp.lab`.
The Wazuh manager archive recorded domain controller Security events
4624 and 4776 for the account.
An interactive-style process launch under the same user was denied from
the SSM service session, so interactive logon remains unverified.
