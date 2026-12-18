import hashlib
import importlib.util
import io
import os
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_STORED, ZipFile

TOOL = Path(__file__).resolve().parents[1] / "tools" / "build.py"
spec = importlib.util.spec_from_file_location("builder", TOOL)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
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
        self.assertIn("Planned archives: 1", dry.stdout)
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

    def add_resource(self):
        name = ENTRY.replace("synthetic", "测试")
        file = self.source / name
        file.parent.mkdir()
        file.write_bytes(self.original)
        self.manifest["entries"].append(dict(self.manifest["entries"][0], path=name))
        return name

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_exact_limit_and_split(self, stdout):
        names = ["res/" + ENTRY, "res/" + self.add_resource()]
        size = 22 + sum(76 + 2 * len(n.encode()) + len(self.original) for n in names)
        with patch.object(builder, "MAX_BYTES", size):
            builder.build(self.manifest, self.source, self.output)
            self.assertEqual(self.output.stat().st_size, size)
        with patch.object(builder, "MAX_BYTES", size - 1):
            builder.build(self.manifest, self.source)
            self.assertIn("Planned archives: 2", stdout.getvalue())
            builder.build(self.manifest, self.source, self.root / "split.wotmod")
        self.assertFalse((self.root / "split.wotmod").exists())
        for index, name in enumerate(names, 1):
            part = self.root / f"split.part{index}.wotmod"
            self.assertIn(part.name, stdout.getvalue())
            self.assertLess(part.stat().st_size, size)
            self.assertNotIn(b"PK\x06\x06", part.read_bytes())
            with ZipFile(part) as archive:
                self.assertEqual(archive.namelist(), [name])
                self.assertEqual(archive.getinfo(name).extra, b"")
                self.assertEqual(archive.read(name), self.original[:31] + b"\xff" + self.original[32:])

    def test_oversized_resource_fails_before_read(self):
        with self.file.open("r+b") as file:
            file.truncate(2**31)
        for args in [("--dry-run",), ("--output", self.output)]:
            result = self.run_cli(*args)
            self.assertIn("exceeds part limit", result.stderr)
        self.assertFalse(self.output.exists())

    @patch.object(builder, "MAX_MEMBERS", 1)
    def test_part_collision_and_duplicate(self):
        self.add_resource()
        existing = self.root / "out.part2.wotmod"
        existing.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "already exists"):
            builder.build(self.manifest, self.source, self.output)
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assertFalse((self.root / "out.part1.wotmod").exists())
        self.manifest["entries"].append(self.manifest["entries"][0])
        with self.assertRaisesRegex(ValueError, "duplicate resource"):
            builder.build(self.manifest, self.source, self.output)

    @patch.object(builder, "MAX_MEMBERS", 1)
    def test_late_failure_leaves_no_parts(self):
        self.add_resource()
        link = os.link

        def fail_second(src, dst):
            if dst.name == "out.part2.wotmod":
                raise FileExistsError(dst)
            link(src, dst)

        with patch.object(os, "link", fail_second), self.assertRaises(FileExistsError):
            builder.build(self.manifest, self.source, self.output)
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_reject_central_offset_sentinel(self):
        with ZipFile(self.output, "w") as archive:
            archive.writestr(ENTRY, self.original)
        with self.output.open("r+b") as file:
            file.seek(archive.start_dir + 42)
            file.write(bytes.fromhex("FFFFFFFF"))
        with self.assertRaisesRegex(ValueError, "classic stored ZIP"):
            builder.verify_part(self.output, {ENTRY: hashlib.sha256(self.original).hexdigest()})

    def test_reject_zip64_local_header_and_directory(self):
        hashes = {ENTRY: hashlib.sha256(self.original).hexdigest()}
        with ZipFile(self.output, "w") as archive:
            with archive.open(ENTRY, "w", force_zip64=True) as member:
                member.write(self.original)
        with self.assertRaisesRegex(ValueError, "classic stored ZIP"):
            builder.verify_part(self.output, hashes)
        with patch("zipfile.ZIP64_LIMIT", 100), ZipFile(self.output, "w") as archive:
            archive.writestr(ENTRY, self.original)
        with self.assertRaisesRegex(ValueError, "classic ZIP directory"):
            builder.verify_part(self.output, hashes)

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
