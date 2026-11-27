#!/usr/bin/env python3
"""Create manifest.json for the package's current non-manifest files."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "manifest.json"


def main() -> None:
    rows = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path == TARGET or "__pycache__" in path.parts:
            continue
        data = path.read_bytes()
        rows.append({"path": path.relative_to(ROOT).as_posix(),
                     "size_bytes": len(data),
                     "sha256": hashlib.sha256(data).hexdigest()})
    payload = {"algorithm": "SHA-256", "scope": "All package files except manifest.json",
               "files": rows}
    TARGET.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {TARGET.name}: {len(rows)} files")


if __name__ == "__main__":
    main()
