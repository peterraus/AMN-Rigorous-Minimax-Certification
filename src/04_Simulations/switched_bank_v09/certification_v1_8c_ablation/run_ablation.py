"""Reproducible A/B/C/D ablation for the fixed R-004 candidates."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import ablation_certifier as cert
from margin_integrity import refresh_manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-cells", type=int, default=1025)
    parser.add_argument("--precision", type=int, default=128)
    parser.add_argument("--gap-target", default="1e-4")
    default_output = Path(__file__).with_name("ablation_results.json")
    parser.add_argument("--output", type=Path, default=default_output)
    args = parser.parse_args()

    budget = {"max_cells": args.max_cells, "precision_bits": args.precision,
              "gap_target": args.gap_target,
              "initial_partition": "single outward-rounded closed Cayley square",
              "priority": "lowest rigorous lower bound first; serial creation tie-break",
              "candidate_witnesses": "same locked training/validation set for all variants",
              "variants": {
                  "A": "direct ABCD interval bounds; no dominance; no local witnesses",
                  "B": "direct ABCD + R-003B bounds; no dominance; no local witnesses",
                  "C": "direct ABCD + R-003B bounds; strict dominance; no local witnesses",
                  "D": "unmodified v1.4c strategy, including strict dominance and cell-local witnesses"}}
    started = time.time()
    results = []
    for variant in ("A", "B", "C", "D"):
        for family, seed in (("binary", 110), ("nonbinary", 102)):
            result = cert.certify(family, seed, variant=variant,
                                  max_cells=args.max_cells,
                                  precision=args.precision,
                                  gap_target=args.gap_target)
            results.append(result)
            print(json.dumps({k: result[k] for k in
                  ("variant", "family", "status", "gap", "visited_cells",
                   "interval_bound_evaluations", "elapsed_seconds", "cpu_seconds",
                   "peak_traced_memory_bytes")}, sort_keys=True), flush=True)
    payload = {"budget_locked_before_run": budget,
               "run_started_unix": started,
               "run_finished_unix": time.time(),
               "results": results}
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    if args.output.resolve() == default_output.resolve():
        refresh_manifest(args.output, Path(__file__).with_name("run_manifest.json"))


if __name__ == "__main__":
    main()
