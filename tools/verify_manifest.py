#!/usr/bin/env python3
"""Verify package manifest and optionally compare a ZIP archive to it."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from pathlib import PurePosixPath
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifest.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_directory() -> set[str]:
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expected = {row["path"]: row for row in payload["files"]}
    for name in expected:
        rel = PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts or "\\" in name:
            raise ValueError(f"unsafe manifest path: {name}")
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
              if p.is_file() and p != MANIFEST and "__pycache__" not in p.parts}
    if actual != set(expected):
        raise ValueError(f"file-list mismatch: missing={sorted(set(expected)-actual)}, "
                         f"unlisted={sorted(actual-set(expected))}")
    for name, row in expected.items():
        data = (ROOT / name).read_bytes()
        if len(data) != row["size_bytes"] or digest(data) != row["sha256"]:
            raise ValueError(f"size/hash mismatch: {name}")
    return set(expected)


def verify_zip(archive: Path, expected: set[str]) -> None:
    prefix = ROOT.name + "/"
    with zipfile.ZipFile(archive) as zf:
        members = [name for name in zf.namelist() if not name.endswith("/")]
        if any(not name.startswith(prefix) for name in members):
            raise ValueError("ZIP contains a file outside the package root")
        files = {name[len(prefix):]: name for name in members}
        if set(files) != expected | {"manifest.json"}:
            raise ValueError(f"ZIP file-list mismatch: expected {len(expected)+1}, got {len(files)}")
        rows = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
        lookup = {item["path"]: item for item in rows}
        for rel, member in files.items():
            data = zf.read(member)
            if rel == "manifest.json":
                if data != MANIFEST.read_bytes():
                    raise ValueError("ZIP contains a different manifest.json")
                continue
            if len(data) != lookup[rel]["size_bytes"] or digest(data) != lookup[rel]["sha256"]:
                raise ValueError(f"ZIP size/hash mismatch: {rel}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()
    try:
        expected = verify_directory()
        print(f"Directory OK: {len(expected)} files")
        if args.zip:
            verify_zip(args.zip.resolve(), expected)
            print("ZIP contents OK")
    except (OSError, ValueError, KeyError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        print(f"Manifest verification failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
