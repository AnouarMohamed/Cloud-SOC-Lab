# Phase 5 case and response pilot

This stage uses a loopback-only DFIR-IRIS deployment on the operator workstation
to test the SOC case handoff without adding AWS compute. The 32 GiB concurrent
SOC target is still outside the existing Free plan deployment. The pilot links
a real indexed Wazuh alert to a review case and stops at the human decision.

## Local DFIR-IRIS service

Use the official `iris-web` tag `v2.4.29` at commit
`340ce04080806a83837b713d01ea70632ee2b3f7`. Keep its checkout in
`.local/phase-5/iris`. The image lock carries the immutable upstream image
digests. The [Compose override](../playbooks/iris-local.override.yml) keeps
the database and queue on the internal Docker backend and publishes only
`127.0.0.1:18445`. The local server uses its own CA and a certificate for
localhost and `127.0.0.1`. Replace the upstream example certificates.
Keep the signing key outside the mounted certificate directories. On this
Fedora host, grant read access to only the pinned nginx image's UID 33 with
`setfacl -m u:33:r certificates/web_certificates/secucorp-local-key.pem`.
The Compose override mounts only the required certificate files and sets
container-specific SELinux labels for the nginx leaf certificate and key.

The [bootstrap helper](../playbooks/prepare_iris_local.py) checks the AWS account
and reads or creates `/secucorp/phase5/iris-local/bootstrap` as SecureString.
It writes the protected, ignored Compose environment file. Startup can emit
the first admin password on stdout, so application and worker container logging
are disabled for this pilot. The database, queue, and reverse proxy retain
their normal logs. Restrict access to the local Docker socket and the private
checkout files.

From the repo root, set `LAB_ACCOUNT_ID` and use the pinned Ansible Python
environment. With the certificates already in the upstream checkout:

```bash
export LAB_ACCOUNT_ID="$(cat .local/account-id)"
export IRIS_DIR="$PWD/.local/phase-5/iris"
rtk proxy .local/ansible-runtime/bin/python playbooks/prepare_iris_local.py "$IRIS_DIR"
rtk proxy docker compose --project-name secucorp-iris \
  --env-file "$IRIS_DIR/.env" -f "$IRIS_DIR/docker-compose.yml" \
  -f "$PWD/playbooks/iris-local.override.yml" up -d
```

Connect to `https://127.0.0.1:18445` with the private CA at
`$IRIS_DIR/certificates/rootCA/irisRootCACert.pem`. Retrieve credentials from
SecureString locally. Keep them out of transcripts. To pause the service, use
the same Compose arguments with `stop`. The case database volume is retained.

## Alert to case

Export one real alert hit over SSM from the Wazuh indexer as JSON. The
`_source` should contain the rule, UTC timestamp, agent and source/destination
metadata required for triage. Avoid exporting unrelated records or raw logs.

```bash
rtk proxy .local/ansible-runtime/bin/python playbooks/wazuh_to_iris.py \
  .local/phase-5/indexed-alert.json \
  --ca "$IRIS_DIR/certificates/rootCA/irisRootCACert.pem" \
  --customer-id 1 --state .local/phase-5/cases
```

The bridge records the Wazuh index and document ID and escalates the alert to
an IRIS case marked awaiting approval. Re-running an already completed handoff
verifies the live case and alert link before returning the existing case.
If an IRIS write loses its response, the private
journal blocks retries that could create a duplicate. Reconcile the source
reference in IRIS before proceeding. The indexer's alerting agent can be the
observer rather than the affected host. The reviewer identifies the affected
instance explicitly.

## Evidence before containment

1. Review the IRIS case and the original Wazuh alert. A human records the
   case, scoped instance, decision, identity and UTC timestamp in an IRIS note.
2. After approval, use the trusted collector to acquire memory and request
   an encrypted EBS snapshot of an attached victim volume. Record the
   snapshot ID and tag it `SecuCorpCase=IRIS-<case-id>`. Wait for completion.
3. Use [the evidence uploader](phase-4.md) with
   `--case-id IRIS-<case-id> --kind memory --source <instance-id>` and the
   actual acquisition time. Preserve both versioned receipt entries.
4. Run `playbooks/check_response_readiness.py` with the case journal,
   `--approval`, `--memory-receipt`, and `--snapshot`. The approval record
   has `case_id`, `instance_id`, `decision` set to `approve-acquisition`,
   `reviewer`, `iris_note_id`, and `approved_utc`. Verify the note and author
   independently in IRIS. The JSON is a reference to the decision, not an
   authentication token.
5. The checker reads AWS and S3. It never changes network state. A future
   containment action must preserve the approved target and evidence order.
   Existing tracked connections can survive security-group changes, so the
   responder must verify session interruption separately.

[AWS security group tracking](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-connection-tracking.html)
and [DFIR-IRIS quick start](https://docs.dfir-iris.org/latest/getting_started/).

## Verified checkpoint

On 2026-12-24, the local reverse proxy was healthy and exposed HTTPS
only on `127.0.0.1:18445`. The pinned IRIS API returned case 2 with
the `awaiting-approval` tag. Alert 1 linked to case 2 and retained the
source reference for the real indexed Wazuh rule 100110 match. The
bridge replay returned case 2 after confirming that link.

The three readiness unit tests passed. Running the readiness checker
with the live case journal alone returned `BLOCKED` before contacting
AWS. A read-only OpenTofu refresh against the Phase 4 inputs returned
no changes. At that checkpoint, the live evidence gate still required an
IRIS decision and acquisition receipts from the approved host.

## Case 2 acquisition

The owner approved memory and disk acquisition for `u3` / `PC-USER` in IRIS
note 1. The note was checked against case 2, the AWS instance ID, and the
stored creation time before collecting evidence.

- The encrypted EBS snapshot was requested from the attached encrypted root
  volume and tagged `SecuCorpCase=IRIS-2`. The checker blocked while AWS
  reported it pending.
- The pinned Velociraptor 0.77.6 offline collector used the built-in
  `Windows.Memory.Acquisition` artifact and S2 compression. Its log showed
  3,998,926,932 image bytes and no errors. The X.509-protected archive was
  3,363,792,586 bytes. The evidence directory was restricted to SYSTEM and
  Administrators.
- The upload used one short-lived S3 PUT scoped to the case object. The URL
  was encrypted to a temporary Windows certificate for delivery and the
  certificate key was removed after use. The operator verified the object
  and custody manifest versions, SHA-256, KMS encryption and governance
  retention. The receipt is `.local/phase-5/IRIS-2/memory-receipt.json`.
  A post-transfer check confirmed the temporary listener and scratch files
  were gone.
- The acquisition archive and private material stay in ignored storage or
  the vault. The collector decryption key is stored in SecureString.

[Velociraptor offline collection](https://docs.velociraptor.app/docs/deployment/offline_collections/) ·
[Windows memory acquisition artifact](https://docs.velociraptor.app/artifact_references/pages/windows.memory.acquisition/)

### Resume case 2

AWS reported encrypted snapshot `snap-00b6315826430ac23` complete at
the 2026-12-24 02:57:51 UTC check. The live evidence gate passed against
the approved target, completed snapshot, versioned memory artifact and
custody manifest. The snapshot metadata and its custody manifest are
also verified in the vault. The metadata checksum covers the AWS
description of the snapshot. The snapshot's disk bytes were not exported.

| Private file | Contents |
|---|---|
| `.local/phase-5/cases/7f119c0bec03ed430c277171fef7b8782cb2b6b9573fd6888814c6508975e081.json` | Wazuh alert link and IRIS case journal |
| `.local/phase-5/IRIS-2-approval.json` | Case 2 acquisition decision verified against IRIS note 1 |
| `.local/phase-5/IRIS-2/memory-run.json` | Collection time, archive size and SHA-256 from the source host |
| `.local/phase-5/IRIS-2/memory-receipt.json` | Verified vault versions and checksums |
| `.local/phase-5/IRIS-2-snapshot-request.json` | Original AWS snapshot response |
| `.local/phase-5/IRIS-2-snapshot.json` | Most recently saved AWS snapshot metadata |
| `.local/phase-5/IRIS-2/snapshot-metadata-receipt.json` | Vault receipt for the completed snapshot's AWS metadata |

Keep these files in the private workspace. The memory archive is in S3.
The local directory also holds the pinned collector, public certificate
and ignored build material. The decryption key can be recovered from
the SecureString at `/secucorp/phase5/IRIS-2/memory-archive-key`.

Run from the repository root after confirming the active AWS account:

```bash
export LAB_ACCOUNT_ID="$(cat .local/account-id)"
aws ec2 describe-snapshots --region eu-west-3 --owner-ids self \
  --snapshot-ids snap-00b6315826430ac23 \
  --query 'Snapshots[0].{SnapshotId:SnapshotId,VolumeId:VolumeId,State:State,Progress:Progress,Encrypted:Encrypted,StartTime:StartTime,Tags:Tags}'
```

When AWS reports `completed`, run the read-only gate:

```bash
.local/ansible-runtime/bin/python playbooks/check_response_readiness.py \
  .local/phase-5/cases/7f119c0bec03ed430c277171fef7b8782cb2b6b9573fd6888814c6508975e081.json \
  --approval .local/phase-5/IRIS-2-approval.json \
  --memory-receipt .local/phase-5/IRIS-2/memory-receipt.json \
  --snapshot snap-00b6315826430ac23
```

The owner approved acquisition only. A subsequent check passed the live
evidence gate again and verified the snapshot metadata and manifest vault
versions. The IRIS case and alert still linked to the exact indexed Wazuh
rule 100110 document. The stored note's target and timestamp matched the
private decision record. The note names the reviewer and was recorded
through the local IRIS administrator account.

## Case 2 containment and rollback

On 2026-12-24, the owner chose to keep `u3` (`PC-USER`) connected for
now. The encrypted containment preview was saved privately. Refresh the
baseline and plan for any later containment decision. EC2 reported the
workstation running privately on its original security
group. A fresh SSM Run Command verified the domain secure channel,
private HTTP to `s1`, one established Wazuh TCP connection, and private DNS
and TCP 443 reachability for both SSM endpoints. A baseline keep-alive
probe returned three HTTP 200 responses on one socket. Windows uses the domain
controller for DNS and uses ports 49152–65535 for dynamic TCP and UDP.

The OpenTofu overlay `u3_containment_instance_id` defaults to null. The
proposed change creates a stateless ACL and associates it with the users
subnet, which currently uses the VPC default ACL. The ACL permits TCP 443
to the two current private SSM endpoint addresses and TCP/UDP 53 to the
domain controller for name resolution. Reply traffic from those addresses
can reach the Windows dynamic port range. Other cross-subnet traffic is
denied, including already tracked flows. The ACL has no additional AWS
charge. It applies at the subnet boundary, so same-subnet traffic and
AWS-exempt traffic such as the VPC resolver and instance metadata are
outside its filtering scope. [AWS network ACL behavior and limitations](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html)

1. Before preparing or applying the containment plan, match STS to the
   canonical egress-off inputs and rerun the evidence gate. Verify that
   `u3` is the only active instance in the users subnet and that the subnet
   interfaces belong to `u3`, `u1` and `u2`. Keep `u1` and
   `u2` stopped for the entire window and pause any starts in that subnet.
   Confirm the default ACL association, current endpoint ENIs, and fresh
   SSM access. Stop for review if the subnet, DNS or endpoint baseline
   changes.
2. Use the canonical inputs plus a private overlay with the approved
   instance ID. Save the encrypted plan under the case's ignored local
   directory. The reviewed diff should add one ACL with four allow rules
   in each direction and one association, with no other resource changes.
   Summarize the plan and cost. Apply the exact saved file only after the
   owner explicitly approves the planned containment.
3. In a private SSM PowerShell session on `PC-USER`, run
   [the keep-alive probe](../playbooks/check_u3_http.ps1) inside a
   script block. Wait for two HTTP 200 responses on one socket before
   applying. Correlate any interruption with the ACL association time.
   If the probe ends before the apply, rerun it and establish a baseline
   before proceeding. A successful command exit alone does not establish
   interruption.
4. Open a fresh SSM session and run a fresh SSM command. Check that new
   HTTP connections to `s1`, LDAP to `srv-ad`, and Wazuh TCP 1514
   to `siem` fail from `u3`. Independently confirm `s1` is still serving
   HTTP from a different lab host. Confirm private SSM DNS and HTTPS still
   work and check the EC2 association. If an intended block fails or
   management is lost, record the failure and prepare the rollback
   immediately through the AWS control plane.
5. To restore access, refresh and save a new encrypted plan with the
   canonical inputs alone. Expect deletion of the temporary association
   and its ACL only. The pinned provider restores the default ACL when
   deleting the association. Summarize the two deletions and their cost
   and wait for the owner's approval of that exact rollback plan.
   After applying it, verify the original ACL association, fresh private
   SSM access, AD DNS and secure channel, private HTTP 200, and Wazuh
   reconnection. Record the actual outcomes in IRIS and stop for Phase 5
   review. [AWS provider association rollback](https://github.com/hashicorp/terraform-provider-aws/blob/v6.75.0/internal/service/ec2/vpc_network_acl_association.go)

## Remaining integration

The tested local pilot links a real Wazuh alert to an IRIS case and checks
evidence acquired by an operator, including memory collected with the
Velociraptor offline collector. Shuffle callbacks, MISP enrichment,
managed Velociraptor orchestration and case notifications still need
integration and live testing. The case bridge and readiness checker
leave containment and its rollback under the owner's control.
