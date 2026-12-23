# Phase 1 runbook

Phase 1 uses two plans. The bootstrap plan creates the state store. Only then
can the lab root initialize its remote backend and save the foundation plan.
Verify the checksum and intended changes, then apply the exact saved file.

## Account preflight

- AWS CLI authenticated through the default profile. The signed-in identity
  was the account root. Use a dedicated administration role for routine lab work.
- Paris reports 16 Standard On-Demand vCPUs. All three AZs offer `t3.medium`.
  Use `eu-west-3a` for this deployment. The full lab needs a quota increase.
- Canonical SSM parameter version 90 resolves to `ami-04d8983ffbc0a7d1b` in
  Paris. Publisher `099720109477`, amd64 Ubuntu Noble build `20261218`.
- Initial tagged-instance inventory showed zero pending or running instances.
- The budget notification recipient is supplied privately. The budget covers
  account spend at $50/month and the schedule stops lab instances at 22:00
  Africa/Casablanca. Confirm the notification email when AWS sends it.

## Bootstrap

The dedicated, rotation-enabled seed key `alias/secucorp-bootstrap-seed`
already exists. Keep it available to decrypt bootstrap state and plans.
The bootstrap root stays local with encrypted state. Back up that encrypted
state privately. The lab has its own key and uses encrypted S3 state with native
lockfiles. Bucket and lab key have deletion protection to preserve recovery.

From the checkout, the local tools are under `.local/bin`. The account and seed
key files are ignored by Git. To inspect the saved plan before deployment:

```bash
export PATH="$PWD/.local/bin:$PATH"
export TF_VAR_account_id="$(cat .local/account-id)"
export TF_VAR_encryption_key_arn="$(cat .local/seed-key-arn)"
rtk proxy sha256sum .local/bootstrap.tfplan
rtk proxy tofu -chdir=bootstrap show -no-color "$PWD/.local/bootstrap.tfplan"
```

After bootstrap, set the lab encryption key from `tofu output -raw lab_key_arn`,
set the approved region, AZ and AMI, and pass the budget recipient in local
variables. Initialize the lab backend with the bootstrap bucket, region, object
key `lab/state`, and `kms_key_id` set to the lab key ARN. Pass a private variable
file and `-out` when planning. Keep plan and output logs under `.local`.
Set `firewall_instance_type = "t3.small"` in the local lab variables for this
account to match the deployed size. The default for eligible accounts is `t3.medium`.

## Costs and stop procedure

The bootstrap plan adds six resources and incurs approximately $1/month for
the lab KMS key plus usage, or $2/month including the seed key. See
[KMS pricing](https://aws.amazon.com/kms/pricing/).

AWS Price List returned $0.0236/hour for the deployed `t3.small`. At 730 hours,
compute is $17.23, two interface endpoints at $0.011/hour each cost $16.06,
and 20 GB of gp3 at $0.0928/GB-month costs $1.86. With two KMS keys, the
default-egress foundation estimate is **$37.15/month** plus usage and tax.
With the firewall stopped, recurring baseline is **about $19.92/month**.
Temporary egress allocates one public IPv4 at $0.005/hour. S3, KMS requests,
endpoint processing and excess data transfer can add charges.

`LAB_ACCOUNT_ID` must match STS before `make start` or `make stop` can act.
The Make targets scope EC2 operations to the lab project tag. Start also requires
`AutoStart=true`. The schedule uses explicit instance IDs supplied by OpenTofu.
Stopping leaves endpoints, keys, and disks deployed. Teardown requires a saved
destroy plan and cost review. Keep the bootstrap bucket and its keys
until all dependent state has been removed or migrated.

## Verification after lab deployment

1. Check instance metadata requires IMDSv2, the root volume is encrypted, the
   firewall ENI has source/destination check off, and the instance has no public
   IPv4 with `lab_egress=false`. Inspect VPC routes and both SSM endpoints.
2. Check the firewall is an online Systems Manager managed node. Open a Session
   Manager session and check `cloud-init status --long`, `systemctl is-active
   nftables`, `sudo nft list ruleset`, and `sysctl net.ipv4.ip_forward`.
3. Check the selected AMI includes nftables `1.0.9-1ubuntu0.2` and an SSM agent
   supporting `ssmmessages`. Cloud-init leaves forwarding disabled if the
   package check fails. The current Noble release manifest lists the pin, but
   the exact running AMI package inventory needs live verification.
4. Test management without internet egress and check the budget and Scheduler
   configuration. Verify a scheduled stop or an approved manual stop and restart.
5. Verify symmetric forwarding when later phases have hosts on both sides.
   Suricata NFQUEUE, mirroring and inline IPS remain phase 3 work.

## Command results so far

`aws sts get-caller-identity`, regional quota and instance offering lookups,
Canonical SSM and EC2 image lookups, and Paris Price List lookups succeeded.
Signed OpenTofu 1.13.13 and signed Session Manager plugin 1.2.835.0 ran locally.
`kms create-key`, key rotation and alias setup succeeded. Bootstrap `init`,
`validate` and `plan -out` succeeded. The plan has 6 additions, no changes or
deletions, and an encrypted payload. After approval, the checksum matched and
applying the saved bootstrap file added all six resources. AWS API checks
confirmed S3 versioning, KMS encryption, all public-access blocks and a
nonpublic bucket policy.

Lab `init` against the new S3 backend succeeded. The first encrypted plan
requested 72 additions. AWS created the network but rejected `t3.medium` under
this account's Free Tier restrictions. The regional EC2 eligibility API listed
`t3.small` with the same architecture and 2 GiB of RAM. The checked retry plan
added only the firewall EC2 instance, its Scheduler IAM policy and the schedule.
It applied successfully with 3 additions and no updates or deletions. SHA-256
`da7778c4d4b2dc80e7eb90def706dd7c4ab1f8b770df435581835f2b817164d6`.

Live AWS checks confirmed 30 active inter-subnet routes to the firewall ENI,
three available endpoints, the $50 budget, and the enabled 22:00 Casablanca
schedule. The firewall has no public IP, requires IMDSv2, uses encrypted gp3,
and has source/destination checks disabled. The Session Manager interactive
command returned its expected marker. SSM Run Command reported cloud-init
complete, nftables `1.0.9-1ubuntu0.2` active, SSM Agent `3.3.4793.0` at snap
revision `13349`, forwarding enabled, default drop, no NAT table, and an external
HTTPS request that failed as expected.

`make stop` reached EC2 state `stopped`. `make start` returned it to `running`.
The firewall and external HTTPS checks passed again over SSM after restart.
The firewall was left running for the nightly schedule.
The instance resource ignores the EC2 provider's source/destination check
default so the managed ENI remains the owner of that setting. The final
OpenTofu refresh plan reported no changes. Both mocked network tests passed.

Live packet forwarding between subnets awaits additional hosts. Allowing
installation egress, scheduled invocation and budget email delivery remain
untested. Check the billing console for credit consumption and service eligibility
before sizing the Windows and SIEM hosts. The firewall's reduced memory must be
reassessed before adding inline inspection.
