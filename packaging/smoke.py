"""Verify built image contents and exercise the toolbox without network access."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def run(*args, **kwargs):
    return subprocess.run(list(args), check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    release = json.loads((args.output / "release.json").read_text())
    for package in release["packages"]:
        image = package["image"] + ":" + release["version"]
        config = json.loads(subprocess.check_output(["docker", "image", "inspect", image]))[0]["Config"]
        labels = config["Labels"]
        assert labels["org.opencontainers.image.revision"] == release["revision"]
        assert labels["org.opencontainers.image.version"] == release["version"]
        assert labels["org.opencontainers.image.source"] == release["source"]
        assert config["User"] == "65532:65532"
        container = subprocess.check_output(["docker", "create", image, "/unused"], text=True).strip()
        try:
            with TemporaryDirectory() as directory:
                source = "/opt/lab/." if package["kind"] == "runtime" else "/bundle/."
                run("docker", "cp", container + ":" + source, directory, stdout=subprocess.DEVNULL)
                root = Path(directory)
                manifest = json.loads((root / "PACKAGE.json").read_text())
                assert manifest["revision"] == release["revision"]
                assert manifest["version"] == release["version"]
                expected = set(manifest["files"]) | {"PACKAGE.json"}
                found = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
                assert found == expected, "Unexpected files in " + image
                for name, metadata in manifest["files"].items():
                    data = (root / name).read_bytes()
                    assert len(data) == metadata["size_bytes"]
                    assert hashlib.sha256(data).hexdigest() == metadata["sha256"]
        finally:
            run("docker", "rm", container, stdout=subprocess.DEVNULL)
        print("Contents verified: " + image, flush=True)
    tools = next(p for p in release["packages"] if p["kind"] == "runtime")
    image = tools["image"] + ":" + release["version"]
    base = ["docker", "run", "--rm", "--platform", "linux/amd64", "--network", "none", "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]
    run(*base, image)
    for command in ("evidence-gate", "store-evidence", "iris-case", "import-dashboards"):
        run(*base, image, command, "--help", stdout=subprocess.DEVNULL)
    run(*base, "--entrypoint", "python", image, "-m", "unittest", "discover",
        "-s", "/opt/lab/playbooks", "-p", "test_response_readiness.py", "-v")
    denied = subprocess.run([*base, image, "evidence-gate", "/not-mounted.json"], capture_output=True, text=True)
    assert denied.returncode != 0 and "BLOCKED: Human approval" in denied.stderr
    print("Toolbox help, approval gate and response unit tests passed without network access.")


if __name__ == "__main__":
    main()
