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
no changes. The next live verification requires the owner's decision
recorded in IRIS and actual acquisition receipts from the approved host.

## Remaining integration

Shuffle callbacks, MISP, Velociraptor and live memory capture are outside this
pilot. A case notification, completed-snapshot and memory round trip, and
containment still need live verification. No live isolation is triggered by
the case bridge or readiness checker.
