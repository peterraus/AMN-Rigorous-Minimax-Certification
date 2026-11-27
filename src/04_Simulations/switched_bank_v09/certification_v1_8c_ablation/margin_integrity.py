"""Recompute cross-candidate margins from serialized rigorous Arb balls."""
from __future__ import annotations

import json
from pathlib import Path

from flint import arb, ctx


MARGIN_PRECISION_BITS = 256


def _result(results: list[dict], variant: str, family: str) -> dict:
    matches = [r for r in results
               if r["variant"] == variant and r["family"] == family]
    if len(matches) != 1:
        raise ValueError(f"expected one {variant}/{family} result, got {len(matches)}")
    return matches[0]


def calculate_margin_records(results: list[dict]) -> dict[str, dict[str, str | bool]]:
    """Enclose L_nonbinary-U_binary and U_nonbinary-L_binary using Arb only."""
    records: dict[str, dict[str, str | bool]] = {}
    with ctx.workprec(MARGIN_PRECISION_BITS):
        for variant in ("A", "B", "C", "D"):
            binary = _result(results, variant, "binary")
            nonbinary = _result(results, variant, "nonbinary")
            lower_difference = (arb(nonbinary["L"]["ball"])
                                - arb(binary["U"]["ball"]))
            opposite_difference = (arb(nonbinary["U"]["ball"])
                                   - arb(binary["L"]["ball"]))
            records[variant] = {
                # Retain the established key, now as the full Arb enclosure of
                # the difference whose lower endpoint decides strict separation.
                "strict_margin_lower": str(lower_difference),
                "opposite_endpoint_difference": str(opposite_difference),
                "strict_separation": bool(lower_difference.lower() > 0),
                "binary_status": binary["status"],
                "nonbinary_status": nonbinary["status"],
            }
    return records


def refresh_manifest(results_path: Path, manifest_path: Path) -> None:
    """Update margins and hashes from the result JSON without float conversion."""
    results_payload = json.loads(results_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    manifest["strict_separation_by_variant"] = calculate_margin_records(
        results_payload["results"])
    manifest["margin_calculation"] = {
        "method": "Arb subtraction of serialized result balls; outward-rounded",
        "precision_bits": MARGIN_PRECISION_BITS,
        "lower_difference": "L_nonbinary - U_binary",
        "opposite_endpoint_difference": "U_nonbinary - L_binary",
        "decision": "strict separation iff lower endpoint of lower_difference > 0",
        "source": results_path.name,
    }

    # The manifest tracks the exact files in new_artifact_sha256. Refresh those
    # digests after a run so its provenance does not silently go stale.
    import hashlib

    for relpath in manifest.get("new_artifact_sha256", {}):
        path = Path(relpath)
        if path.name == results_path.name and path.parent == results_path.parent:
            artifact = results_path
        elif path.is_file():
            artifact = path
        else:
            raise FileNotFoundError(f"manifest artifact is missing: {relpath}")
        manifest["new_artifact_sha256"][relpath] = hashlib.sha256(
            artifact.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
