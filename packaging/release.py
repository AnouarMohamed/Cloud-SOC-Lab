"""Build release inputs from an explicit Git commit, never the working directory."""

import argparse
from datetime import datetime, timezone
import fnmatch
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/AnouarMohamed/Cloud-SOC-Lab"
REGISTRY = "ghcr.io/anouarmohamed"
COMMON = ("LICENSE", "README.md", "docs/packages.md", "docs/versions.md")
BLOCKED_PARTS = {".git", ".local", ".terraform", ".venv", "__pycache__", "external"}
BLOCKED_PATTERNS = (
    ".env*", "*.tfstate*", "*.tfplan", "*.plan", "*.pem", "*.key", "*.pfx", "*.p12",
    "*.kdbx", "*.pcap*", "*.raw", "*.mem", "*.dmp", "*.e01", "*.aff4", "*.evtx",
    "*receipt*", "*credential*", "*secret*", "*approval*.json",
)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def safe_path(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or any(p in BLOCKED_PARTS for p in path.parts):
        return False
    if any(fnmatch.fnmatchcase(path.name.lower(), p) for p in BLOCKED_PATTERNS):
        return False
    if ".tfvars" in path.name and not path.name.endswith(".example.tfvars"):
        return False
    return True


def select_files(package, tracked):
    selected = set(COMMON)
    for name in tracked:
        if PurePosixPath(name).name == ".gitkeep":
            continue
        if any(fnmatch.fnmatchcase(name, pattern) for pattern in package["include"]):
            selected.add(name)
    if not selected - set(COMMON):
        raise ValueError(f"Package {package['name']} has no payload")
    for name in selected:
        if not safe_path(name):
            raise ValueError(f"Refusing private or evidence path: {name}")
        if name not in tracked:
            raise ValueError(f"Missing committed source: {name}")
        if tracked[name][0] not in {"100644", "100755"}:
            raise ValueError(f"Only regular committed files can be packaged: {name}")
    return sorted(selected)


def archive(path, payload, prefix, epoch):
    with path.open("wb") as destination:
        with gzip.GzipFile(filename="", mode="wb", fileobj=destination, mtime=epoch) as zipped:
            with tarfile.open(fileobj=zipped, mode="w") as tar:
                for name in sorted(payload):
                    data, mode = payload[name]
                    item = tarfile.TarInfo(prefix + "/" + name)
                    item.size, item.mode, item.mtime = len(data), mode, epoch
                    item.uid = item.gid = 0
                    item.uname = item.gname = "root"
                    tar.addfile(item, BytesIO(data))


def prepare(output, revision, version):
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?", version):
        raise ValueError("Use a version such as v0.1.0")
    commit = git("rev-parse", "--verify", revision + "^{commit}").decode().strip()
    epoch = int(git("show", "-s", "--format=%ct", commit))
    created = datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    tracked = {}
    for entry in git("ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            mode, kind, blob = meta.decode().split()
            tracked[name.decode()] = (mode, blob)
    definitions = json.loads(git("show", commit + ":packaging/packages.json"))
    if len({p["name"] for p in definitions}) != len(definitions):
        raise ValueError("Duplicate package names")
    output.mkdir(parents=True, exist_ok=False)
    (output / "assets").mkdir()
    release = {"schema_version": 1, "version": version, "revision": commit,
               "source": REPOSITORY, "created": created, "packages": []}
    for package in definitions:
        if not re.fullmatch(r"[a-z][a-z0-9-]*", package["name"]):
            raise ValueError("Invalid package name")
        if package["kind"] not in {"bundle", "runtime"}:
            raise ValueError("Unknown package kind")
        payload = {}
        files = {}
        for name in select_files(package, tracked):
            data = git("cat-file", "blob", tracked[name][1])
            if len(data) > 32 * 1024 * 1024:
                raise ValueError("Unexpected large release file: " + name)
            payload[name] = (data, 0o755 if tracked[name][0] == "100755" else 0o644)
            files[name] = {"sha256": hashlib.sha256(data).hexdigest(), "size_bytes": len(data)}
        metadata = {"name": "cloud-soc-lab-" + package["name"], "kind": package["kind"],
                    "description": package["description"], "version": version,
                    "revision": commit, "source": REPOSITORY, "license": "AGPL-3.0", "files": files}
        payload["PACKAGE.json"] = ((json.dumps(metadata, indent=2) + "\n").encode(), 0o644)
        context = output / "contexts" / package["name"]
        for name, (data, mode) in payload.items():
            path = context / "bundle" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(mode)
        # Operator umask can be 077; payload directories must be traversable by
        # the image's unprivileged user without changing any private host path.
        (context / "bundle").chmod(0o755)
        for path in (context / "bundle").rglob("*"):
            if path.is_dir():
                path.chmod(0o755)
        dockerfile = "Toolbox" if package["kind"] == "runtime" else "Bundle"
        (context / "Dockerfile").write_bytes(git("show", f"{commit}:packaging/{dockerfile}.Dockerfile"))
        filename = f"{metadata['name']}-{version}.tar.gz"
        archive(output / "assets" / filename, payload, metadata["name"] + "-" + version, epoch)
        release["packages"].append({k: metadata[k] for k in ("name", "kind", "description")} | {
            "context": "contexts/" + package["name"], "archive": filename,
            "image": REGISTRY + "/" + metadata["name"], "files": len(files),
        })
    (output / "release.json").write_text(json.dumps(release, indent=2) + "\n")
    (output / "assets" / "lab-report.pdf").write_bytes(git("show", commit + ":docs/lab-report.pdf"))
    print(f"Prepared {len(definitions)} packages from committed source {commit}.")


def build(output):
    release = json.loads((output / "release.json").read_text())
    for package in release["packages"]:
        args = ["docker", "build", "--platform", "linux/amd64", "--tag", package["image"] + ":" + release["version"]]
        values = {"VERSION": release["version"], "REVISION": release["revision"],
                  "CREATED": release["created"], "PACKAGE": package["name"], "DESCRIPTION": package["description"]}
        for key, value in values.items():
            args += ["--build-arg", key + "=" + value]
        subprocess.run([*args, str(output / package["context"])], check=True)


def publish(output):
    release = json.loads((output / "release.json").read_text())
    # Complete the collision check before publishing any image in this release.
    for package in release["packages"]:
        image = package["image"] + ":" + release["version"]
        found = subprocess.run([
            "gh", "api", "--paginate", "/users/AnouarMohamed/packages/container/"
            + package["name"] + "/versions?per_page=100",
            "--jq", ".[] | .metadata.container.tags[]",
        ], capture_output=True, text=True)
        if found.returncode == 0 and release["version"] in found.stdout.splitlines():
            raise ValueError("Version already exists; choose a new version: " + image)
        if found.returncode and "HTTP 404" not in found.stderr:
            raise ValueError("Registry preflight failed; no images published: " + image)
    for package in release["packages"]:
        image = package["image"] + ":" + release["version"]
        result = subprocess.run(["docker", "push", image], check=True, capture_output=True, text=True)
        digests = re.findall(r"digest: (sha256:[a-f0-9]{64})", result.stdout + result.stderr)
        if not digests:
            raise ValueError("Registry did not report a digest for " + image)
        package["digest"] = digests[-1]
        package["tags"] = [release["version"], "sha-" + release["revision"][:12]]
        if "-" not in release["version"]:
            package["tags"].append("latest")
        for tag in package["tags"][1:]:
            target = package["image"] + ":" + tag
            subprocess.run(["docker", "tag", image, target], check=True)
            subprocess.run(["docker", "push", target], check=True, stdout=subprocess.DEVNULL)
        print(image + "@" + package["digest"], flush=True)
    assets = output / "assets"
    (assets / "ghcr-release.json").write_text(json.dumps(release, indent=2) + "\n")
    checksums = [hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name
                 for p in sorted(assets.iterdir()) if p.is_file() and p.name != "SHA256SUMS"]
    (assets / "SHA256SUMS").write_text("\n".join(checksums) + "\n")
    rows = ["# SecuCorp lab packages " + release["version"], "",
            "One runnable operator toolbox and eight source/configuration bundles.", "",
            "Source: `" + release["revision"] + "`. The lab's AWS deployment is unchanged.", "",
            "| Package | Type | Version digest |", "|---|---|---|"]
    rows += [f"| `{p['image']}:{release['version']}` | {p['kind']} | `{p['digest']}` |" for p in release["packages"]]
    rows += ["", "See [package usage and extraction](" + REPOSITORY + "/blob/" + release["revision"] + "/docs/packages.md).",
             "Every source bundle is also available below as a tar archive. SHA256SUMS covers all assets.",
             "GHCR package visibility is checked separately; initial GitHub package visibility can require an owner setting change.", ""]
    (output / "release-notes.md").write_text("\n".join(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("prepare", "build", "publish"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--version", default="v0.1.0")
    args = parser.parse_args()
    if args.operation == "prepare":
        prepare(args.output, args.revision, args.version)
    elif args.operation == "build":
        build(args.output)
    else:
        publish(args.output)


if __name__ == "__main__":
    main()
