# v1.8c margin integrity audit

Date: 2026-11-23
Purpose: preserve the original manifest values and explain the corrected, reproducible margins without changing the ablation's saved L/U results.

## Finding and cause

`run_ablation.py` writes `ablation_results.json`; it did not calculate or write the separate `run_manifest.json`. No checked-in source code calculated `strict_margin_lower`. Those four values were present as static manifest data and had no recorded source operands, arithmetic precision, or connection to the final serialized result balls. Consequently, they do not represent the separation differences in the archived `ablation_results.json`.

The exact upstream calculation that produced the old literals cannot be recovered from this workspace. The established defect is missing provenance and a stale/unbound manifest field, not a demonstrated error in the saved L/U certificates. Ordinary binary64 subtraction does not reproduce the old literals. The correction derives the manifest values directly from the archived Arb ball strings at 256-bit precision and makes future runner executions refresh them from their own output.

## Inputs and preserved originals

- Original `run_manifest.json` SHA-256: `9f380181fed46d6ac66ba19f28233fe1d8a3b23d4c1e772f9bebfbdf706aa145`.
- `ablation_results.json` SHA-256, unchanged by this correction: `640ec19847f1fe9cdf167a10c9bf238e4cfd32277113c20f7d568cfc3f8a7767`.
- Original margins as stored in the manifest:

| Variant | Original `strict_margin_lower` |
|---|---|
| A | `[-0.0436898152756723 +/- 1.65e-17]` |
| B | `[0.000584881380395474 +/- 4.38e-19]` |
| C | `[0.000584881380395474 +/- 4.38e-19]` |
| D | `[0.000859593381414614 +/- 5.61e-20]` |

The regression check against these original manifest balls failed before correction, as expected. The mismatch was approximately (2\times10^{-16}), much larger than the recorded radii.

## Recalculation definition

For each variant, parse the saved `L` and `U` `ball` strings as Arb at 256-bit working precision. Compute outward-rounded enclosures
\[
\Delta_{low}=L_{nonbinary}-U_{binary},\qquad
\Delta_{opp}=U_{nonbinary}-L_{binary}.
\]
The `strict_margin_lower` field now stores the full Arb enclosure of Δlow; strict separation is certified exactly when its lower endpoint is positive. The `opposite_endpoint_difference` field stores the full enclosure of Δopp. No conversion to `float`, decimal midpoint, or ordinary subtraction is used in this path. The saved L/U/gap result file is unchanged.

## Corrected 256-bit Arb enclosures

The endpoint operands below are the Arb balls in `ablation_results.json`; full unabridged strings remain in that file. The difference balls are regenerated into `run_manifest.json`.

| Variant | Saved (L_N) ball | Saved (U_B) ball | Corrected Δlow enclosure | Corrected Δopp enclosure | Strict? |
|---|---|---|---|---|---|
| A | `[0.9078471279543471121066255956889780598546376317477187620749940618551493432700 +/- 2.69e-78]` | `[0.9515369432300191703407170019019885781873985809754985448999040431485452498530 +/- 1.41e-77]` | `[-0.0436898152756720582340914062130105183327609492277797828249099812933959065830 +/- 2.33e-77]` | `[0.0464718146384061118784683273904477091805504448812711465846884794657164697449 +/- 5.39e-77]` | No |
| B | `[0.9521218246104148522031873026186140214842063918171030963768472282374689064335 +/- 3.74e-77]` | `[0.9515369432300191703407170019019885781873985809754985448999040431485452498530 +/- 1.41e-77]` | `[0.0005848813803956818624703007166254432968078108416045514769431850889236565805 +/- 6.37e-77]` | `[0.0010900807413484437042212017599086757721586942991831411179804447660843521311 +/- 6.19e-77]` | Yes |
| C | `[0.9521218246104148522031873026186140214842063918171030963768472282374689064335 +/- 3.74e-77]` | `[0.9515369432300191703407170019019885781873985809754985448999040431485452498530 +/- 1.41e-77]` | `[0.0005848813803956818624703007166254432968078108416045514769431850889236565805 +/- 6.37e-77]` | `[0.0010900807413484437042212017599086757721586942991831411179804447660843521311 +/- 6.19e-77]` | Yes |
| D | `[0.9520790530926175653925564603797468949289052961810602569738843572180449559269 +/- 1.32e-77]` | `[0.9512194597112026914987405884100673505946445748890720238224661515959443919419 +/- 3.84e-77]` | `[0.0008595933814148738938158719696795443342607212919882331514182056221005639850 +/- 6.00e-77]` | `[0.0010564032882920447961892395909590737562366796265152159631816285196757817801 +/- 7.33e-77]` | Yes |

For A, the candidate separation fails. B and C retain rigorous positive separation despite not meeting their per-candidate gap targets. D has rigorous positive separation and its two individual candidate gaps meet the configured target.

## Corrective files and verification

- Added `margin_integrity.py` for Arb-only recomputation and manifest refresh.
- Updated `run_ablation.py` to refresh margins and tracked artifact hashes after writing its default result file.
- Added `test_margin_integrity.py`; it checks that the manifest encloses the saved L/U subtraction, verifies the opposite endpoint difference, and tests the strict-separation decision.
- Updated the README's margin values and test count.
- The correction does not modify the benchmark, model, optimization engine, R-004 record, previous certificates, or `ablation_results.json`.

The full regression and project test results, refreshed SHA-256 digests, and final Git state are recorded in the task report accompanying this audit.
