"""Read-only verification of the approval and evidence for an IRIS case."""

import argparse
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

import boto3


def require(condition, message):
    if not condition:
        raise ValueError(message)


def utc(value):
    timestamp = datetime.fromisoformat(value)
    require(timestamp.utcoffset() is not None, "Timestamp must include a UTC offset.")
    return timestamp.astimezone(timezone.utc)


def verify_stored(s3, ref, bucket, prefix, account, filename):
    key = ref["key"]
    require(
        ref["bucket"] == bucket and re.fullmatch(re.escape(prefix) + r"[a-f0-9]{32}/" + re.escape(filename), key),
        "Receipt is not in this case's vault prefix.",
    )
    version = ref["version_id"]
    require(bool(version) and version != "null", "Evidence receipt lacks a version ID.")
    address = {"Bucket": bucket, "Key": key, "VersionId": version, "ExpectedBucketOwner": account}
    result = s3.head_object(**address, ChecksumMode="ENABLED")
    require(
        result.get("ChecksumSHA256") == base64.b64encode(bytes.fromhex(ref["sha256"])).decode()
        and result.get("ContentLength") == ref["size_bytes"]
        and result.get("ServerSideEncryption") == "aws:kms",
        "Stored checksum, size or encryption does not match the receipt.",
    )
    retention = s3.get_object_retention(**address)["Retention"]
    require(
        retention.get("Mode") == "GOVERNANCE" and retention["RetainUntilDate"] > datetime.now(timezone.utc),
        "Evidence version is not under active governance retention.",
    )
    return address


def verify(args):
    require(args.approval and args.memory_receipt and args.snapshot, "Human approval, a memory receipt, and a completed snapshot are required.")
    case = json.loads(args.case.read_text())
    approval = json.loads(args.approval.read_text())
    case_id = int(case["case_id"])
    instance_id = approval["instance_id"]
    require(re.fullmatch(r"i-[a-f0-9]{17}", instance_id), "Invalid target instance ID.")
    require(
        case.get("status") == "awaiting_human_approval"
        and case_id > 0 and approval["case_id"] == case_id
        and approval["decision"] == "approve-acquisition"
        and bool(approval["iris_note_id"]) and bool(approval["reviewer"]),
        "Approval must identify the matching IRIS case, reviewer and decision note.",
    )
    approved = utc(approval["approved_utc"])
    require(utc(case["case_created_utc"]) <= approved <= datetime.now(timezone.utc), "Approval time is outside the case timeline.")
    require(re.fullmatch(r"snap-[a-f0-9]{17}", args.snapshot), "Invalid snapshot ID.")

    account = os.environ["LAB_ACCOUNT_ID"]
    region = os.environ.get("LAB_REGION", "eu-west-3")
    session = boto3.Session(region_name=region)
    require(session.client("sts").get_caller_identity()["Account"] == account, "AWS account does not match LAB_ACCOUNT_ID.")
    ec2 = session.client("ec2")
    instance = ec2.describe_instances(InstanceIds=[instance_id])["Reservations"][0]["Instances"][0]
    tags = {item["Key"]: item["Value"] for item in instance.get("Tags", [])}
    require(
        tags.get("Project") == "SecuCorpCloudSOC"
        and re.fullmatch(r"u[1-3]|s[1-6]|srv-ad", tags.get("Name", "")),
        "Instance is not a scoped lab victim.",
    )
    volumes = {device["Ebs"]["VolumeId"] for device in instance["BlockDeviceMappings"]}
    snapshot = ec2.describe_snapshots(SnapshotIds=[args.snapshot], OwnerIds=[account])["Snapshots"][0]
    snapshot_tags = {item["Key"]: item["Value"] for item in snapshot.get("Tags", [])}
    require(
        snapshot["State"] == "completed" and snapshot["Encrypted"] and snapshot["VolumeId"] in volumes
        and snapshot["StartTime"] >= approved and snapshot_tags.get("SecuCorpCase") == f"IRIS-{case_id}",
        "Snapshot must be completed, encrypted, acquired after approval, and bound to the victim and case.",
    )

    s3 = session.client("s3")
    bucket = f"secucorp-evidence-{account}-{region}"
    prefix = f"cases/IRIS-{case_id}/"
    receipt = json.loads(args.memory_receipt.read_text())
    require(0 < receipt["custody_manifest"]["size_bytes"] <= 65536, "Invalid custody manifest size.")
    require(receipt["artifact"]["size_bytes"] > 0, "Memory evidence is empty.")
    require(
        receipt["artifact"]["key"].rsplit("/", 1)[0] == receipt["custody_manifest"]["key"].rsplit("/", 1)[0],
        "The artifact and custody manifest must belong to the same vault upload.",
    )
    address = verify_stored(s3, receipt["custody_manifest"], bucket, prefix, account, "custody.json")
    stream = s3.get_object(**address)["Body"]
    try:
        manifest = json.loads(stream.read(65537))
    finally:
        stream.close()
    require(
        manifest["case_id"] == f"IRIS-{case_id}" and manifest["source"] == instance_id
        and manifest.get("artifact_kind") == "memory"
        and approved <= utc(manifest["acquired_utc"]) <= utc(manifest["artifact"]["verified_utc"])
        and manifest["artifact"] == receipt["artifact"],
        "Custody manifest does not bind a post-approval memory artifact to this victim and case.",
    )
    verify_stored(s3, receipt["artifact"], bucket, prefix, account, "artifact")
    print("Evidence prerequisites verified. Independently authenticate the IRIS approval note before any containment decision.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--memory-receipt", type=Path)
    parser.add_argument("--snapshot")
    try:
        verify(parser.parse_args())
    except (KeyError, ValueError, OSError) as error:
        raise SystemExit(f"BLOCKED: {error}") from None


if __name__ == "__main__":
    main()
