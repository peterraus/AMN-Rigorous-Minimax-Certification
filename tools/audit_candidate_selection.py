#!/usr/bin/env python3
"""Audit the saved 40-run candidate selection without running an optimizer."""
from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "src" / "04_Simulations" / "switched_bank_v09"
sys.path.insert(0, str(SIM / "certification_v1_3b"))

import certifier  # noqa: E402


def main() -> int:
    config = certifier._read_config(SIM / "benchmark_config.json")
    report_path = SIM / "results" / "benchmark_v1_2a" / "FULL_BENCHMARK_REPORT.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    selected = certifier._select_official_candidates(config, report)
    output = {}
    for family, record in selected.items():
        stated = report["best_training_selected_candidate_per_family"][family]
        if int(record["seed"]) != int(stated["seed"]):
            raise ValueError(f"selected seed mismatch for {family}")
        output[family] = {
            "seed": int(record["seed"]),
            "locked_vector_normalized": record["locked_vector_normalized"],
            "J_train_total": record["J_train_total"],
            "matches_report": True,
        }
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
