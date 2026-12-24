"""Upload an artifact and its verified custody manifest to the SecuCorp vault."""

import argparse
import base64
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
from uuid import uuid4

import boto3


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def write_verified(s3, bucket, account, key, data, sha256, content_type):
    checksum = base64.b64encode(sha256.digest()).decode("ascii")
    target = {"Bucket": bucket, "Key": key, "ExpectedBucketOwner": account}
    upload = s3.put_object(
        **target,
        Body=data,
        ContentType=content_type,
        ChecksumAlgorithm="SHA256",
        ChecksumSHA256=checksum,
        IfNoneMatch="*",
    )
    version = upload.get("VersionId")
    if not version or version == "null":
        raise RuntimeError(f"Vault returned no object version for {key}")
    head = s3.head_object(**target, VersionId=version, ChecksumMode="ENABLED")
    retention = s3.get_object_retention(**target, VersionId=version)["Retention"]
    if head.get("ChecksumSHA256") != checksum or head.get("ServerSideEncryption") != "aws:kms":
        raise RuntimeError(f"Vault checksum or encryption verification failed for {key}")
    if retention.get("Mode") != "GOVERNANCE" or retention["RetainUntilDate"] <= datetime.now(timezone.utc):
        raise RuntimeError(f"Vault has no active governance retention for {key}")
    return {
        "bucket": bucket,
        "key": key,
        "version_id": version,
        "sha256": sha256.hexdigest(),
        "size_bytes": head["ContentLength"],
        "retained_until_utc": retention["RetainUntilDate"].isoformat(),
        "verified_utc": utc_timestamp(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--source", required=True, help="Evidence source or asset reference")
    parser.add_argument("--method", required=True, help="Acquisition tool, version and method")
    parser.add_argument("--kind", choices=("artifact", "memory", "disk-export"), default="artifact")
    parser.add_argument("--acquired-utc", required=True, help="Acquisition timestamp ending in Z")
    parser.add_argument("--region", default="eu-west-3")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.case_id):
        parser.error("Use 1–64 letters, digits, underscores or hyphens for the case ID.")
    try:
        acquired = datetime.strptime(args.acquired_utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        parser.error("Use YYYY-MM-DDTHH:MM:SSZ for the acquisition timestamp.")
    if acquired > datetime.now(timezone.utc):
        parser.error("The acquisition timestamp is in the future.")

    account = os.environ.get("LAB_ACCOUNT_ID")
    if not account or not re.fullmatch(r"\d{12}", account):
        parser.error("Set LAB_ACCOUNT_ID to the reviewed lab account.")
    session = boto3.Session(region_name=args.region)
    caller = session.client("sts").get_caller_identity()
    if caller["Account"] != account:
        parser.error("The active AWS identity does not match LAB_ACCOUNT_ID.")
    bucket = f"secucorp-evidence-{account}-{args.region}"
    s3 = session.client("s3")
    prefix = f"cases/{args.case_id}/{uuid4().hex}"
    with args.artifact.open("rb") as data:
        info = os.fstat(data.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 5_000_000_000:
            parser.error("Supply a regular artifact no larger than 5 GB.")
        digest = hashlib.file_digest(data, "sha256")
        data.seek(0)
        artifact = write_verified(s3, bucket, account, f"{prefix}/artifact", data, digest, "application/octet-stream")

    manifest = {
        "schema_version": 1,
        "case_id": args.case_id,
        "acquired_utc": args.acquired_utc,
        "source": args.source,
        "acquisition_method": args.method,
        "artifact_kind": args.kind,
        "artifact_filename": args.artifact.name,
        "vault_operator_arn": caller["Arn"],
        "artifact": artifact,
    }
    content = (json.dumps(manifest, indent=2) + "\n").encode()
    receipt = write_verified(
        s3, bucket, account, f"{prefix}/custody.json", BytesIO(content),
        hashlib.sha256(content), "application/json",
    )
    print(json.dumps({"artifact": artifact, "custody_manifest": receipt}, indent=2))


if __name__ == "__main__":
    main()
