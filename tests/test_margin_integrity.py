from __future__ import annotations

import json
from pathlib import Path
import unittest

from flint import arb, ctx

from margin_integrity import MARGIN_PRECISION_BITS, calculate_margin_records


HERE = Path(__file__).resolve().parents[1] / "reference_results"


def encloses(outer: arb, inner: arb) -> bool:
    return outer.lower() <= inner.lower() and outer.upper() >= inner.upper()


class AblationMarginIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads((HERE / "ablation_results.json").read_text())
        cls.manifest = json.loads((HERE / "run_manifest.json").read_text())

    def test_manifest_margins_enclose_saved_endpoint_subtractions(self):
        records = calculate_margin_records(self.results["results"])
        with ctx.workprec(MARGIN_PRECISION_BITS):
            for variant, record in records.items():
                saved = arb(self.manifest["strict_separation_by_variant"][variant]
                            ["strict_margin_lower"])
                calculated = arb(record["strict_margin_lower"])
                self.assertTrue(encloses(saved, calculated), variant)

    def test_opposite_endpoint_difference_is_serialized_and_enclosed(self):
        records = calculate_margin_records(self.results["results"])
        with ctx.workprec(MARGIN_PRECISION_BITS):
            for variant, record in records.items():
                binary = next(r for r in self.results["results"]
                              if r["variant"] == variant and r["family"] == "binary")
                nonbinary = next(r for r in self.results["results"]
                                 if r["variant"] == variant and r["family"] == "nonbinary")
                expected = (arb(nonbinary["U"]["ball"])
                            - arb(binary["L"]["ball"]))
                actual = arb(record["opposite_endpoint_difference"])
                self.assertTrue(encloses(actual, expected), variant)

    def test_strict_separation_status_uses_rigorous_lower_endpoint(self):
        records = calculate_margin_records(self.results["results"])
        with ctx.workprec(MARGIN_PRECISION_BITS):
            for variant, record in records.items():
                margin = arb(record["strict_margin_lower"])
                self.assertEqual(record["strict_separation"], margin.lower() > 0,
                                 variant)
            self.assertFalse(records["A"]["strict_separation"])
            for variant in ("B", "C", "D"):
                self.assertTrue(records[variant]["strict_separation"])

if __name__ == "__main__":
    unittest.main()
