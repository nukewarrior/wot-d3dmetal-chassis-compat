#!/usr/bin/env python3
"""Build a local, data-only WoT archive from independently verified entries."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import struct
import tempfile
from zipfile import BadZipFile, LargeZipFile, ZIP_STORED, ZipFile, ZipInfo

STRIDE, WEIGHT = 40, 28
SUFFIX = ".primitives_processed"


def resource_path(value):
    if not isinstance(value, str) or not value or any(
        ord(c) < 32 or c in "\\:" for c in value
    ):
        raise ValueError("invalid resource path")
    parts = value.split("/")
    if any(p in {"", ".", ".."} for p in parts):
        raise ValueError(f"unsafe resource path: {value!r}")
    if not value.startswith("vehicles/") or not value.endswith(SUFFIX):
        raise ValueError(f"not a supported vehicle primitive: {value}")
    return PurePosixPath(value)


def patch(data, streams):
    if not isinstance(streams, list) or not streams:
        raise ValueError("missing verified vertex streams")
    ranges = []
    for stream in streams:
        start, count = stream["offset"], stream["count"]
        if type(start) is not int or type(count) is not int or start < 0 or count < 1:
            raise ValueError("invalid vertex range")
        end = start + count * STRIDE
        if end > len(data):
            raise ValueError("vertex range outside resource")
        ranges.append((start, end, stream["expected_changes"]))
    ranges.sort()
    result = bytearray(data)
    previous = 0
    changes = 0
    for start, end, expected in ranges:
        if start < previous or type(expected) is not int or expected < 1:
            raise ValueError("overlapping stream or invalid expected count")
        previous = end
        actual = 0
        for i in range(start + WEIGHT, end, STRIDE):
            if data[i + 1] + data[i + 2] > 255:
                raise ValueError("invalid normalized weight sum for this layout")
            if data[i] != data[i + 2]:
                result[i] = data[i + 2]
                actual += 1
        if actual != expected:
            raise ValueError(f"expected {expected} changes, found {actual}")
        changes += actual
    return result, changes


MAX_BYTES = 18 * 2**30 // 10
MAX_MEMBERS = 65534  # Avoid the ZIP64 count sentinel.
END_SIZE = 22


def plan_parts(entries, root):
    seen = set()
    parts = [[]]
    size = END_SIZE
    for entry in entries:
        rel = resource_path(entry["path"])
        key = str(rel).casefold()
        if key in seen:
            raise ValueError(f"duplicate resource path: {rel}")
        seen.add(key)
        file = root.joinpath(*rel.parts).resolve(strict=True)
        if not file.is_relative_to(root) or not file.is_file():
            raise ValueError(f"invalid staged input: {rel}")
        name = "res/" + str(rel)
        # Stored entries have two copies of the name and no extras or comments.
        cost = file.stat().st_size + 30 + 46 + 2 * len(name.encode("utf-8"))
        if cost + END_SIZE > MAX_BYTES:
            raise ValueError(f"resource exceeds part limit: {rel}")
        if size + cost > MAX_BYTES or len(parts[-1]) >= MAX_MEMBERS:
            parts.append([])
            size = END_SIZE
        parts[-1].append((file, name, entry))
        size += cost
    return parts


def verify_part(path, hashes):
    size = path.stat().st_size
    with path.open("rb") as raw, ZipFile(path) as archive:
        raw.seek(-END_SIZE, os.SEEK_END)
        sig, disk, start, count, total, length, offset, comment = struct.unpack(
            "<4s4H2IH", raw.read(END_SIZE)
        )
        if (size > MAX_BYTES or sig != b"PK\x05\x06" or disk or start or comment
                or count != total or total != len(hashes) or total > MAX_MEMBERS
                or offset != archive.start_dir or offset + length + END_SIZE != size):
            raise ValueError("invalid classic ZIP directory or part limit exceeded")
        if archive.namelist() != list(hashes):
            raise ValueError("archive member list changed")
        for info in archive.infolist():
            if not 0 <= info.header_offset < offset:
                raise ValueError(f"invalid classic stored ZIP offset: {info.filename}")
            raw.seek(info.header_offset)
            header = raw.read(30)
            if (info.extra or info.extract_version != 20 or info.compress_type != ZIP_STORED
                    or header[:4] != b"PK\x03\x04"
                    or header[4:6] != b"\x14\x00" or header[28:] != bytes(2)):
                raise ValueError(f"expected classic stored ZIP: {info.filename}")
            if hashlib.sha256(archive.read(info)).hexdigest() != hashes[info.filename]:
                raise ValueError(f"archive read-back failed: {info.filename}")


def build(manifest, source_root, output=None):
    root = Path(source_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("source root is not a directory")
    if manifest["schema"] != 1 or manifest["layout"] != "bgra-float2-stride40-weight28":
        raise ValueError("unsupported manifest schema or layout")
    for key in ("region", "client_version", "client_build"):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            raise ValueError(f"missing {key}")
    entries = manifest["entries"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("no verified entries")
    if output is not None:
        output = Path(output).absolute()
        if output.suffix != ".wotmod" or os.path.lexists(output):
            raise ValueError("use a new .wotmod output path")
        if output.parent.resolve().is_relative_to(root):
            raise ValueError("output must be outside the staged input tree")
    parts = plan_parts(entries, root)
    if not output:
        total = sum(process_part(part)[0] for part in parts)
        print(f"Planned archives: {len(parts)}")
        return len(entries), total

    targets = [output] if len(parts) == 1 else [
        output.with_name(f"{output.stem}.part{i}.wotmod") for i in range(1, len(parts) + 1)
    ]
    for target in targets:
        if os.path.lexists(target):
            raise ValueError(f"output already exists: {target}")

    total = 0
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        for part, target in zip(parts, targets):
            temp = Path(directory) / target.name
            with ZipFile(temp, "x", compression=ZIP_STORED, allowZip64=False) as archive:
                changed, hashes = process_part(part, archive)
                total += changed
            verify_part(temp, hashes)
        # Publish only verified parts and undo our links if a later name races us.
        with ExitStack() as rollback:
            for target in targets:
                os.link(Path(directory) / target.name, target)
                rollback.callback(target.unlink, missing_ok=True)
            rollback.pop_all()
    for target in targets:
        print(target)
    return len(entries), total


def process_part(part, archive=None):
    hashes = {}
    total = 0
    for file, name, entry in part:
        data = file.read_bytes()
        expected_sha = entry["sha256"]
        if not re.fullmatch(r"[a-f0-9]{64}", expected_sha) or (
            hashlib.sha256(data).hexdigest() != expected_sha
        ):
            raise ValueError(f"source SHA-256 mismatch: {name}")
        try:
            output_bytes, changed = patch(data, entry["streams"])
        except ValueError as e:
            raise ValueError(f"{name}: {e}") from e
        total += changed
        if archive:
            archive.writestr(ZipInfo(name), output_bytes)
            hashes[name] = hashlib.sha256(output_bytes).hexdigest()
    return total, hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="staged directory containing vehicles/")
    parser.add_argument("--manifest", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        files, changes = build(manifest, args.source, args.output)
    except (ValueError, OSError, KeyError, TypeError, BadZipFile, LargeZipFile) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(f"{files} resources; {changes} patched bytes; {'dry run only' if args.dry_run else 'build complete'}")


if __name__ == "__main__":
    main()
