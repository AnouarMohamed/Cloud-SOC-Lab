"""Regression checks for the boundary between public source and private lab data."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from release import COMMON, archive, safe_path, select_files


class ReleaseTests(unittest.TestCase):
    def test_private_material_and_evidence_paths_are_rejected(self):
        for path in [".local/input.json", "tofu/.terraform/keys.json", "docs/../secret.txt",
                     "/absolute.txt", "ansible/.env", "docs/case-receipt.json",
                     "tofu/lab.tfvars.json", "forensics/case.mem", "forensics/key.pem",
                     "simulations/external/exercise.py", "state.tfstate.backup"]:
            with self.subTest(path=path):
                self.assertFalse(safe_path(path))
        self.assertTrue(safe_path("tofu/lab.example.tfvars"))
        self.assertTrue(safe_path("docs/evidence/screenshots/pack/01-roster.png"))

    def test_accidentally_tracked_private_file_fails_closed(self):
        tracked = {p: ("100644", "blob") for p in COMMON}
        tracked["detections/.env"] = ("100644", "blob")
        with self.assertRaisesRegex(ValueError, "private or evidence"):
            select_files({"name": "detections", "include": ["detections/**"]}, tracked)

    def test_symlinks_are_never_packaged(self):
        tracked = {p: ("100644", "blob") for p in COMMON}
        tracked["detections/config.yml"] = ("120000", "link")
        with self.assertRaisesRegex(ValueError, "regular committed"):
            select_files({"name": "detections", "include": ["detections/**"]}, tracked)

    def test_selection_is_explicit_and_excludes_unrelated_content(self):
        tracked = {p: ("100644", "blob") for p in (*COMMON, "detections/rules.xml", "docs/unrelated.md")}
        selected = select_files({"name": "detections", "include": ["detections/**"]}, tracked)
        self.assertIn("detections/rules.xml", selected)
        self.assertNotIn("docs/unrelated.md", selected)
        self.assertNotIn(".local/ignored-key", selected)

    def test_archives_have_stable_bytes(self):
        with TemporaryDirectory() as directory:
            a, b = Path(directory) / "a.tar.gz", Path(directory) / "b.tar.gz"
            payload = {"LICENSE": (b"license", 0o644), "tool": (b"source", 0o755)}
            archive(a, payload, "test-v0.1.0", 1700000000)
            archive(b, payload, "test-v0.1.0", 1700000000)
            self.assertEqual(hashlib.sha256(a.read_bytes()).digest(), hashlib.sha256(b.read_bytes()).digest())


if __name__ == "__main__":
    unittest.main()
