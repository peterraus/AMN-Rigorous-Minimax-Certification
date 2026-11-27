# Technical adaptations in this preparation copy

No model, objective, interval bound, certifier, optimizer, or scientific result code was edited.

| File | Adaptation | Reason and effect |
|---|---|---|
| `tests/test_margin_integrity.py` | The test's fixture directory was changed from its original source directory to the package's `reference_results/` directory. | Prevents duplicating two large archived result/manifest files under `tests/`. Test logic and assertions are otherwise unchanged; fixtures remain byte-identical to the archived source records. |
| `tools/create_manifest.py`, `tools/verify_manifest.py`, `tools/compare_reference.py`, `tools/audit_candidate_selection.py` | New package support tools. | Create/check package integrity, compare saved numerical result records, and audit the fixed candidate selection from saved runs without running an optimizer. These tools do not change the research algorithms. |

All existing research source files were copied without modification and retain the relative directory structure expected by their `__file__`-relative imports. No absolute local paths were introduced.
