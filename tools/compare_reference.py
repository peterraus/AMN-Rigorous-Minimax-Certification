#!/usr/bin/env python3
"""Compare numerical reproduction fields while ignoring runtime metadata."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys



ROOT = Path(__file__).resolve().parents[1]
IGNORED = {"elapsed_seconds", "cpu_seconds", "peak_traced_memory_bytes"}


def normalize(value):
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items() if k not in IGNORED}
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("r004", "ablation", "margins"))
    parser.add_argument("generated", type=Path)
    args = parser.parse_args()
    if args.kind == "margins":
        from flint import arb, ctx

        generated = json.loads(args.generated.read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "reference_results" / "run_manifest.json").read_text(encoding="utf-8"))
        with ctx.workprec(256):
            for variant, record in generated.items():
                reference = manifest["strict_separation_by_variant"][variant]
                for key in ("strict_margin_lower", "opposite_endpoint_difference"):
                    outer, inner = arb(reference[key]), arb(record[key])
                    if outer.lower() > inner.lower() or outer.upper() < inner.upper():
                        print(f"Margin enclosure mismatch: {variant}/{key}", file=sys.stderr)
                        return 1
                for key in ("strict_separation", "binary_status", "nonbinary_status"):
                    if reference[key] != record[key]:
                        print(f"Margin status mismatch: {variant}/{key}", file=sys.stderr)
                        return 1
        print("Margin reference enclosures match (256-bit Arb)")
        return 0
    ref_name = "R004_fresh.json" if args.kind == "r004" else "ablation_results.json"
    generated = json.loads(args.generated.read_text(encoding="utf-8"))
    reference = json.loads((ROOT / "reference_results" / ref_name).read_text(encoding="utf-8"))
    if args.kind == "ablation":
        ignored_outer = {"run_started_unix", "run_finished_unix"}
        generated = {k: v for k, v in generated.items() if k not in ignored_outer}
        reference = {k: v for k, v in reference.items() if k not in ignored_outer}
    if normalize(generated) != normalize(reference):
        print("Numerical/reference mismatch. Inspect output and input hashes; do not claim exact reproduction.",
              file=sys.stderr)
        return 1
    print(f"Reference match: {ref_name} (runtime metadata ignored)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
