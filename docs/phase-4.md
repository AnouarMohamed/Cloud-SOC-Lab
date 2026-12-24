# Phase 4 evidence vault

Phase 4 adds the evidence store without changing the existing network or
workloads. The forensic instance is disabled in the deployed configuration.
Incident response still requires human approval,
successful evidence acquisition, and verified storage before isolation.

## Design

- A private versioned bucket uses a dedicated rotating KMS key and one-day
  governance retention. Set `evidence_retention_days` to a whole number
  between 1 and 30. The vault denies requests made using EC2 instance-profile
  credentials and rejects plaintext or alternate encryption overrides. Use a
  trusted operator or a separately authorized collector.
- A separate private SSE-S3 bucket accepts access log delivery from the vault
  in the same account only. Access logs expire after seven days. The vault has
  no automatic evidence expiry, and deletion does not force-empty either bucket.
- Governance retention protects a specific object version. It can be bypassed
  with a privileged request. The lab procedure waits for retention to expire
  and uses exact version IDs.

[AWS Object Lock considerations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)
and [S3 access logging](https://docs.aws.amazon.com/AmazonS3/latest/userguide/enable-server-access-logging.html).

## Operator workflow

The local egress-off inputs are `.local/phase-4-evidence/lab.tfvars.json`.
They keep the previous deployment enabled and add the evidence module.
The operator runs the uploader from the checkout using the existing pinned
Python runtime with boto3 and botocore CRT. It performs one upload, verifies
its stored SHA-256, version and governance retention, and uploads a separate
manifest. It accepts regular files up to 5 GB. Larger images require a
multipart acquisition process and independent checksum verification.

```bash
export LAB_ACCOUNT_ID="$(cat .local/account-id)"
rtk proxy .local/ansible-runtime/bin/python forensics/store_evidence.py \
  /path/to/artifact --case-id CASE-001 --source 'asset or evidence reference' \
  --method 'collection tool and version' --acquired-utc 'YYYY-MM-DDTHH:MM:SSZ'
```

Keep the receipt in private storage. The [chain-of-custody template](../forensics/chain-of-custody.md)
covers the approval reference and subsequent transfers. Analysis uses a
verified copy. The original remains locked. Fetch exact object versions and
compare the downloaded SHA-256 with the manifest.

## Optional forensic workspace

Set `enable_forensic_host=true` in a separate reviewed plan to provision a
private Ubuntu host at `172.16.50.10` with an encrypted 30 GiB disk, IMDSv2 and
an SSM-only instance role. The first apply starts it briefly for provisioning
then stops it. Future ordinary starts omit it. On the Free plan the staged
default is `m7i-flex.large`. Use `LAB_HOSTS=forensic make start` for a named
session once it exists. Check the two-vCPU allowance and the persistent EBS cost
before approving a deployment. The optional host plan is mocked, not live-tested.

Volatility 3 `2.28.2` started and displayed its CLI help from a local virtual
environment at `.local/phase-4-evidence/volatility`. Memory analysis requires a
verified memory image and matching symbols. Plaso, Timesketch, Hayabusa,
Chainsaw, Sleuth Kit and Autopsy were not installed in this stage.

## Cleanup

After the case closes and retention expires, remove only reviewed object
versions and delete markers. Preserve access logs for the required interval.
Empty both buckets deliberately before planning vault teardown. Deleting a
KMS key would make surviving evidence unreadable, so check for object versions,
exports and dependent cases before planning key deletion.

## Scope and evidence

The encrypted plan `.local/phase-4-evidence/vault.tfplan` had 15 additions
and no changes or deletions. Its SHA-256 was
`a68157ee552b4462f5083fbf534a1b7b2801e7ab78ed28ff223a4f6630b2918a`.
OpenTofu applied that file. There is one new customer-managed KMS key at about
$1/month plus metered storage and API requests.

Case `VAULT-SMOKE` contains a labeled verification artifact and its custody
manifest. The uploader confirmed KMS encryption, SHA-256, exact version IDs
and active governance retention on both objects. The versioned artifact
download matched the original bytes. The receipt is
`.local/phase-4-evidence/smoke-receipt.json`. Access logging was configured
and verified via the S3 API.
S3 denied deletion of the retained test version and denied an attempt to
override KMS with SSE-S3. All four public-access controls were enabled.
An access log object arrived during the next session. Inspection confirmed it
recorded `REST.GET.OBJECT_LOCK_CONFIGURATION` for the vault.
The final OpenTofu refresh returned no changes and all seven tests passed.

Full forensic tool deployment, live memory acquisition and automatic
case-response integration still require verification. This deployment did not
add an attacker or run any exercise.
