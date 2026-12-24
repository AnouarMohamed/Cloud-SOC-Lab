# SecuCorp packages on GHCR

This repository releases one runnable Python toolbox and eight focused
source/configuration bundles under `ghcr.io/anouarmohamed/`. They distribute
the existing lab components. Deploy the infrastructure through the reviewed
OpenTofu procedure and configure it with Ansible.

**Published release:** [v0.1.0](https://github.com/AnouarMohamed/Cloud-SOC-Lab/releases/tag/v0.1.0).
On 24 December 2026 all nine packages were public and passed anonymous pulls
by digest, downloaded-image payload checks and offline toolbox tests.
The [digest index](releases/v0.1.0.json) records the exact image references;
the [verification record](releases/v0.1.0-verification.json) records results.

## Package catalogue

Each name below has the prefix `ghcr.io/anouarmohamed/cloud-soc-lab-`.

| Suffix | Type | Contents |
|---|---|---|
| `tools` | Runnable Linux amd64 image | Evidence gate, custody uploader, IRIS case bridge and dashboard importer with pinned Python dependencies |
| `detections` | Content bundle | Wazuh rules/decoders, Sigma rules and Falco workload rules |
| `dashboards` | Content bundle | Four Wazuh investigation dashboards, generator and importer |
| `opentofu` | Content bundle | Foundation, modules, provider locks and mocked tests |
| `ansible` | Content bundle | Provisioning playbooks, roles, collection pins and required detection assets |
| `response` | Content bundle | Case bridge, readiness gate, local IRIS templates and response procedure |
| `forensics` | Content bundle | Evidence uploader, custody template and evidence procedures |
| `kubernetes` | Content bundle | K3s/Falco playbooks, private workload, audit policy and telemetry checks |
| `report` | Content bundle | Illustrated report, PDF, owner architecture, reviewed screenshots and public runbooks |

Version tags use `v0.1.0` format. Each release also has a `sha-<12-character
commit>` tag; stable releases update `latest`. Prefer a version digest from
the release's `ghcr-release.json` when you need an exact artifact. Existing
version tags are checked before publication and are not overwritten by the
release script.

Every package includes the repository license, source revision and
`PACKAGE.json`, which lists each payload file's SHA-256 and size. The eight
content bundles have no executable entrypoint. Their payload is `/bundle`.
The toolbox payload is `/opt/lab`.

Bundles preserve repository paths. Some Ansible plays and helpers reference
sibling components; use the corresponding bundles together or a checkout of
the recorded source revision. They are reusable release inputs, rather than
preconfigured Wazuh, IRIS or Kubernetes service containers.

## Use the toolbox

Starting it without a subcommand prints help and makes no cloud request:

```bash
docker run --rm --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges \
  ghcr.io/anouarmohamed/cloud-soc-lab-tools:v0.1.0
```

Available commands are `evidence-gate`, `store-evidence`, `iris-case` and
`import-dashboards`. Each accepts `--help`. The image runs as UID/GID 65532
by default. For protected host files, set `--user "$(id -u):$(id -g)"` and
mount only the inputs that command needs.

To run a read-only evidence check, mount the private case directory and AWS
configuration at runtime. Use absolute host paths and your reviewed account
ID. The following uses Bash and sends no approval or credential values into
the image layers:

```bash
docker run --rm --read-only --cap-drop ALL \
  --security-opt no-new-privileges \
  --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$HOME/.aws,dst=/home/soc/.aws,readonly" \
  --mount "type=bind,src=$PWD/.local/phase-5,dst=/cases,readonly" \
  -e LAB_ACCOUNT_ID -e AWS_PROFILE -e AWS_REGION \
  ghcr.io/anouarmohamed/cloud-soc-lab-tools:v0.1.0 evidence-gate --help
```

Replace `--help` with the reviewed case journal, approval reference, memory
receipt and snapshot arguments from the [case runbook](phase-5.md).
The evidence gate uses AWS HTTPS but changes no network access. Evidence
uploads and IRIS case creation require their explicit subcommands and inputs;
review those procedures before executing them.

`import-dashboards` checks the private Phase 6 account input at
`/opt/lab/.local/phase-6/lab.tfvars.json`. Mount that single file read-only
when importing. For the existing loopback SSM/IRIS endpoints, Linux
`--network host` makes the host's private forwards reachable from the tool.
Mount the relevant CA file and use its container path. Keep TLS verification
and the documented human approval barrier. Do not mount a Docker socket or
use `--privileged`.

Offline help and gate unit tests are exercised in the image. Live AWS/IRIS
operations inside the container require separately supplied credentials and
have not been asserted by these offline tests. Host-based live verification
is recorded in [progress](progress.md).

## Extract a content bundle

A content bundle is an OCI image containing files. Create a stopped container,
copy its payload, then remove that stopped container. No code is started:

```bash
image=ghcr.io/anouarmohamed/cloud-soc-lab-detections:v0.1.0
container_id=$(docker create "$image" /unused)
mkdir -p secucorp-detections
docker cp "$container_id:/bundle/." ./secucorp-detections/
docker rm "$container_id"
```

The GitHub release also supplies a `.tar.gz` for each package, the report PDF,
`ghcr-release.json` with pushed digests, and `SHA256SUMS` for the release assets.
These provide a public download path independent of registry authentication.
Extract into a new directory and verify `PACKAGE.json` before using files.

## Publication and verification

The [package definitions](../packaging/packages.json) are explicit allowlists.
`packaging/release.py` reads file blobs from the selected Git commit. Ignored
and untracked files never enter a context. It rejects private inputs, state,
plans, credentials, raw evidence, symlinks and unexpectedly large files.
It never copies the operator's checkout wholesale into a build.

The runtime uses the official Python `3.14.11-slim-trixie` image pinned to
`sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0`.
Its eight dependency wheels are pinned in
[`requirements.lock`](../packaging/requirements.lock) and were verified
against official PyPI release hashes. The eight content images use `scratch`,
so no operating system or third-party service binaries are repackaged.

The GHCR workflow builds and tests on relevant pull requests and main pushes.
A pushed version tag publishes all nine images and creates a GitHub release.
The workflow uses the repository's short-lived `GITHUB_TOKEN`; no registry
secret is stored in this repository. Only the tag path performs publication.

```bash
python3 -m unittest discover -s packaging -p 'test_*.py' -v
python3 packaging/release.py prepare --revision HEAD --version v0.1.0 \
  --output /absolute/path/to/a/new/release-directory
python3 packaging/release.py build --output /absolute/path/to/a/new/release-directory
python3 packaging/smoke.py --output /absolute/path/to/a/new/release-directory
```

Smoke checks copy every built image's payload out, compare exact file sets
and hashes, and run the toolbox's four help commands and response tests with
network disabled, a read-only root filesystem and all capabilities dropped.
This verifies distribution and approval gating; it does not establish new
live detections or authorize containment.

New GHCR packages can start private even when their source repository is
public. Check actual package visibility before promising anonymous pulls.
If GitHub requires an owner change, open the package settings, select
**Change visibility → Public**, and confirm the package name. Authenticated
pulls and the public release archives remain available while that setting
is pending. GitHub documents public packages as free; the Container registry
currently has free image storage and bandwidth.
[GitHub registry documentation](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
· [GitHub Packages billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages).
