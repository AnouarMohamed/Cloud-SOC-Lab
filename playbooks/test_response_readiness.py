import base64
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from check_response_readiness import verify, verify_stored


class ResponseReadinessTests(unittest.TestCase):
    def test_missing_approval_does_not_contact_aws(self):
        with patch("check_response_readiness.boto3.Session") as session:
            with self.assertRaisesRegex(ValueError, "Human approval"):
                verify(SimpleNamespace(approval=None, memory_receipt=None, snapshot=None))
        session.assert_not_called()

    def test_approval_is_bound_to_the_case_before_aws(self):
        with TemporaryDirectory() as directory:
            case = Path(directory) / "case.json"
            case.write_text(json.dumps({"case_id": 1, "status": "awaiting_human_approval"}))
            approval = Path(directory) / "approval.json"
            approval.write_text(json.dumps({"case_id": 2, "instance_id": "i-1234567890abcdef0"}))
            with patch("check_response_readiness.boto3.Session") as session:
                with self.assertRaisesRegex(ValueError, "matching IRIS case"):
                    verify(SimpleNamespace(case=case, approval=approval, memory_receipt=True, snapshot=True))
            session.assert_not_called()

    def test_custody_checks_use_exact_version_and_reject_expired_retention(self):
        bucket = "test-bucket"
        prefix = "cases/IRIS-1/"
        ref = {
            "bucket": bucket,
            "key": prefix + "a" * 32 + "/artifact",
            "version_id": "pinned-version",
            "sha256": "b" * 64,
            "size_bytes": 10,
        }
        s3 = Mock()
        s3.head_object.return_value = {
            "ChecksumSHA256": base64.b64encode(bytes.fromhex(ref["sha256"])).decode(),
            "ContentLength": 10,
            "ServerSideEncryption": "aws:kms",
        }
        now = datetime.now(timezone.utc)
        s3.get_object_retention.return_value = {
            "Retention": {"Mode": "GOVERNANCE", "RetainUntilDate": now + timedelta(hours=1)}
        }
        found = verify_stored(s3, ref, bucket, prefix, "123456789012", "artifact")
        self.assertEqual(found["VersionId"], "pinned-version")
        s3.head_object.assert_called_once_with(**found, ChecksumMode="ENABLED")
        s3.get_object_retention.return_value["Retention"]["RetainUntilDate"] = now - timedelta(seconds=1)
        with self.assertRaisesRegex(ValueError, "active governance retention"):
            verify_stored(s3, ref, bucket, prefix, "123456789012", "artifact")


if __name__ == "__main__":
    unittest.main()
