# v1.8c algebra and minimax ablation

This directory contains a separate study only. It does not replace or modify the official minimax certifier, R-004 results, benchmark files, or earlier certificates. The complete Ohira/R-003B derivation is in `OHIRA_R003B_ALGEBRA.md`; the isolated ablation copy and runner are `ablation_certifier.py` and `run_ablation.py`.

## Locked protocol

Before execution the runner locked: 128-bit Arb/Acb precision; at most 1,025 visited cells; gap target `1e-4`; the same outward-rounded closed Cayley square, best-first priority (lowest rigorous lower bound, then creation serial), canonical locked training/validation witness set, frequencies, candidate vectors, and input files. It ran A–D for binary seed 110 and nonbinary seed 102. Each ablation used the same setup; D additionally retains the original certifier's verified cell-local witnesses by definition.

| Variant | Cell lower bound | Strict state dominance | Cell-local witnesses |
|---|---|---:|---:|
| A | Direct ABCD intervals | No | No |
| B | Direct ABCD + R-003B | No | No |
| C | Direct ABCD + R-003B | Yes | No |
| D | Full v1.4c method | Yes | Yes |

The original v1.4c certifier and its source hash remain unchanged. D's L, U, and gap reproduce the archived R-004 endpoint records at 128 bits for both candidates.

## Ablation results

`ablation_results.json` contains every endpoint enclosure, unresolved cell, witness, timing, memory reading and source/input hash. Candidate gaps and cross-candidate margins are computed from the serialized Arb endpoint balls. `margin_integrity.py` performs the subtraction at 256-bit precision with outward rounding; the full lower-difference and opposite-endpoint-difference enclosures are stored in `run_manifest.json`. See `MARGIN_INTEGRITY_AUDIT_v1_8c.md` for the preserved original values and correction rationale.

| Variant | Candidate | Status at `1e-4` | Gap `U-L` | Visited cells | Bound evaluations | Wall s | CPU s | Peak traced Python bytes |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A | Binary | Resource limit | 0.04572273294 | 1,025 | 185,664 | 71.609 | 71.199 | 58,869,271 |
| A | Nonbinary | Resource limit | 0.04443889697 | 1,025 | 185,664 | 68.663 | 68.307 | 17,667,709 |
| B | Binary | Resource limit | 0.000340999043 | 1,025 | 254,208 | 65.941 | 65.759 | 7,660,489 |
| B | Nonbinary | Resource limit | 0.000164200318 | 1,025 | 268,800 | 68.997 | 68.841 | 5,718,089 |
| C | Binary | Resource limit | 0.000340999043 | 1,025 | 157,401 | 56.651 | 56.508 | 13,803,794 |
| C | Nonbinary | Resource limit | 0.000164200318 | 1,025 | 175,138 | 60.383 | 60.219 | 10,200,371 |
| D | Binary | Gap certified | 0.00009920987475 | 341 | 75,429 | 38.728 | 38.634 | 5,697,149 |
| D | Nonbinary | Gap certified | 0.00009760003212 | 653 | 121,998 | 49.411 | 49.203 | 5,697,065 |

| Variant | `L_nonbinary` lower endpoint | `U_binary` upper endpoint | Rigorous lower bound on separation margin | Strict separation? |
|---|---:|---:|---:|---:|
| A | 0.907847127954347 | 0.951536943230019 | −0.043689815275672058… | No |
| B | 0.952121824610415 | 0.951536943230019 | +0.000584881380395681… | Yes |
| C | 0.952121824610415 | 0.951536943230019 | +0.000584881380395681… | Yes |
| D | 0.952079053092618 | 0.951219459711203 | +0.000859593381414873… | Yes |

“Resource limit” means the requested per-candidate `1e-4` gap was not reached before the shared cell cap. It does **not** invalidate rigorous bounds already obtained. B and C still prove strict separation because the nonbinary lower endpoint exceeds the binary upper endpoint. D reaches the per-candidate gap target for both and gives the stronger strict separation.

## Interpretation

- Adding R-003B (A→B) tightened the gap by roughly 134× for the binary candidate and 271× for the nonbinary candidate at the same cell cap. Bound evaluations increased because R-003B was evaluated for all 64 states without dominance. This is evidence of a tighter bound, not a lower raw cost by itself.
- Adding strict dominance (B→C) preserved the same candidate gaps while reducing counted bound evaluations by about 38.1% (binary) and 34.8% (nonbinary). In this run it improved compute cost, not the final gap.
- Full D also adds cell-local witnesses. It reduced U and used fewer cells than the 1,025 cap; both candidates reached the configured gap. D is not a clean one-feature comparison with C because it restores this original witness step.
- `peak_traced_memory_bytes` is Python `tracemalloc` memory and excludes FLINT/Arb native allocations. Absolute wall/CPU time includes tracing overhead and should only be compared within this run. The count is one direct or R-003B state-cell bound evaluation, not the number of primitive Arb operations.
- Each returned interval is rigorous for the locked model and inputs. No parameter optimization was performed. The result compares the two fixed R-004 candidates only and says nothing about global optimality over either design family.

## Reproduction and checks

From the project root:

```sh
.venv/bin/python 04_Simulations/switched_bank_v09/certification_v1_8c_ablation/run_ablation.py --max-cells 1025 --precision 128 --gap-target 1e-4
.venv/bin/python -m pytest -q
git diff --check
```

The test run reports **194 passed, 4 warnings, 86 subtests passed**: 186 pre-existing tests, five algebra checks in `test_v1_8c_algebra.py`, and three margin-integrity regression checks in `test_margin_integrity.py`. The warnings are the existing Sobol balance warning. `git diff --check` returned success. All original R-004 dependency hashes checked against the archived manifest still match, including benchmark configuration/protocol, model, optimization engine, official candidate files, v1.3b certifier and v1.4c certifier.

## Algebraic conclusion

Ohira's `eta_O=P2/P1` and AMN's `T=P_L/P_av` are not identical: `P1/P_av` varies with load. After terminating Ohira's port 1 with the finite Thevenin source and making the nonsingular Z-to-ABCD conversion, the exact load-dependent `T` recovers AMN's `alpha`, `beta`, `u`, `T_max`, and center `c`; the `sech²` factorization follows algebraically. This is substantial overlap, not a priority finding. Full equation-level inspection of Yamada–Ohira 2017 remains outstanding before any claim that the explicit hyperbolic-ball statement is new.
