import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZIP_STORED, ZipFile

TOOL = Path(__file__).resolve().parents[1] / "tools" / "build.py"
ENTRY = "vehicles/synthetic/Chassis.primitives_processed"


class PackageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "input"
        self.file = self.source / ENTRY
        self.file.parent.mkdir(parents=True)
        self.original = bytes.fromhex("AABBCC") + bytes(28) + bytes.fromhex("0000FF00") + bytes(8)
        self.file.write_bytes(self.original)
        self.manifest = {
            "schema": 1, "layout": "bgra-float2-stride40-weight28",
            "region": "synthetic", "client_version": "0", "client_build": "0",
            "entries": [{"path": ENTRY, "sha256": hashlib.sha256(self.original).hexdigest(),
                         "streams": [{"offset": 3, "count": 1, "expected_changes": 1}]}],
        }
        self.plan = self.root / "plan.json"
        self.output = self.root / "out.wotmod"

    def run_cli(self, *args):
        self.plan.write_text(json.dumps(self.manifest))
        return subprocess.run([sys.executable, str(TOOL), "--source", str(self.source),
                               "--manifest", str(self.plan), *map(str, args)],
                              capture_output=True, text=True)

    def test_dry_run_and_round_trip(self):
        dry = self.run_cli("--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertFalse(self.output.exists())
        built = self.run_cli("--output", self.output)
        self.assertEqual(built.returncode, 0, built.stderr)
        with ZipFile(self.output) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.namelist(), ["res/" + ENTRY])
            self.assertEqual(archive.infolist()[0].compress_type, ZIP_STORED)
            out = archive.read("res/" + ENTRY)
        self.assertEqual(len(out), len(self.original))
        self.assertEqual([(i, b) for i, (a, b) in enumerate(zip(self.original, out)) if a != b],
                         [(31, 255)])
        self.assertEqual(self.file.read_bytes(), self.original)

    def test_stale_hash_creates_no_archive(self):
        self.file.write_bytes(self.original + b"x")
        result = self.run_cli("--output", self.output)
        self.assertIn("SHA-256 mismatch", result.stderr)
        self.assertFalse(self.output.exists())

    def test_unsafe_path(self):
        self.manifest["entries"][0]["path"] = "vehicles/../" + ENTRY
        result = self.run_cli("--output", self.output)
        self.assertIn("unsafe resource path", result.stderr)
        self.assertFalse(self.output.exists())

    def test_wrong_offset(self):
        self.manifest["entries"][0]["streams"][0]["offset"] = 30
        result = self.run_cli("--output", self.output)
        self.assertIn("outside resource", result.stderr)
        self.assertFalse(self.output.exists())

    def test_count_mismatch(self):
        self.manifest["entries"][0]["streams"][0]["expected_changes"] = 2
        result = self.run_cli("--output", self.output)
        self.assertIn("expected 2 changes", result.stderr)
        self.assertFalse(self.output.exists())

    def test_refuses_overwrite(self):
        self.output.write_bytes(b"keep")
        result = self.run_cli("--output", self.output)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
