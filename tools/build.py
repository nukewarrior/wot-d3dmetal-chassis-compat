#!/usr/bin/env python3
"""Build a local, data-only WoT archive from independently verified entries."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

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
    temp = archive = None
    seen, hashes = set(), {}
    total = 0
    try:
        if output:
            with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as fp:
                temp = Path(fp.name)
            archive = ZipFile(temp, "w", compression=ZIP_STORED)
        for entry in entries:
            rel = resource_path(entry["path"])
            key = str(rel).casefold()
            if key in seen:
                raise ValueError(f"duplicate resource path: {rel}")
            seen.add(key)
            file = root.joinpath(*rel.parts).resolve(strict=True)
            if not file.is_relative_to(root) or not file.is_file():
                raise ValueError(f"invalid staged input: {rel}")
            data = file.read_bytes()
            expected_sha = entry["sha256"]
            if not re.fullmatch(r"[a-f0-9]{64}", expected_sha) or (
                hashlib.sha256(data).hexdigest() != expected_sha
            ):
                raise ValueError(f"source SHA-256 mismatch: {rel}")
            try:
                output_bytes, changed = patch(data, entry["streams"])
            except ValueError as e:
                raise ValueError(f"{rel}: {e}") from e
            total += changed
            if archive:
                name = "res/" + str(rel)
                archive.writestr(ZipInfo(name), output_bytes)
                hashes[name] = hashlib.sha256(output_bytes).hexdigest()
        if archive:
            archive.close()
            archive = None
            with ZipFile(temp) as check:
                if check.namelist() != list(hashes):
                    raise ValueError("archive member list changed")
                for name, digest in hashes.items():
                    if hashlib.sha256(check.read(name)).hexdigest() != digest:
                        raise ValueError(f"archive read-back failed: {name}")
            os.link(temp, output)  # publish atomically without replacing an existing file
    finally:
        if archive:
            archive.close()
        if temp:
            temp.unlink(missing_ok=True)
    return len(seen), total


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
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(f"{files} resources; {changes} patched bytes; {'dry run only' if args.dry_run else args.output}")


if __name__ == "__main__":
    main()
