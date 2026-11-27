# License matrix — AMN v1.0.0 release candidate

**Licensed in this local candidate; not yet published.** The author has approved BSD-3-Clause for project code and CC BY 4.0 for project-developed synthetic data and reproduction documentation. Scope below excludes third-party software and any material not controlled by the author.

| Package path | Contents | License and notice | Scope notes |
|---|---|---|---|
| `src/**/*.py`, `tests/*.py`, `tools/*.py` (15 Python files) | Project-developed model, certifiers, ablation code, tests, package utilities | BSD-3-Clause; `Copyright (c) 2026 Peter Sjöblom`; `All rights reserved.`; full terms in root `LICENSE` | Includes the documented test fixture path adaptation. No third-party source code is included. |
| `src/**/benchmark_config.json`; `src/**/results/benchmark_v1_2a/*.json` (40 seed records and benchmark report); `reference_results/*.json`; `outputs/*.json` | Synthetic benchmark input/configuration, saved candidate records, archived comparison records, and fresh v2.4f reproduction outputs | CC BY 4.0; attribution to Peter Sjöblom; changes must be identified; canonical terms: <https://creativecommons.org/licenses/by/4.0/legalcode.en> | Research records are synthetic; no hardware measurements or external datasets. All 40 seed files are included. |
| Markdown documentation, including `README.md`, `REPRODUCE.md`, `PROVENANCE.md`, technical reports and release notes | Project-developed reproduction documentation | CC BY 4.0; same attribution and change notice | The historical `QA_v2_4e.md` and `QA_v2_4f.md` preserve the state and findings at those earlier preparation stages; current license/publication status is in `RELEASE_QA_v2_4h.md`. |
| `CITATION.cff`, `requirements.txt`, `PROVENANCE.json`, `manifest.json` | Citation, dependency declarations, provenance and integrity metadata | CC BY 4.0 as reproduction documentation/metadata | `CITATION.cff` includes author name, affiliation, ORCID and abstract. No email or DOI is included. Mixed package licensing is explained here rather than represented as one CFF license value. |
| Third-party dependencies named in `requirements.txt` | NumPy 2.5.5, SciPy 1.18.1, python-flint 0.9.0, installed separately | Not licensed by this package | No wheels, binaries or dependency source are included. Users must follow the dependency and component notices of the exact distribution they install. |

## Attribution

Suggested attribution for reuse of the CC BY material: “Peter Sjöblom, *AMN R-004 and A–D Reproduction Package*, v1.0.0, licensed CC BY 4.0; changes, if any, identified by the reuser.” Cite any exact deposited version using its actual DOI only after one exists.

Do not apply this matrix to excluded source material, third-party dependencies, institutional marks, or external works mentioned by name. The CC BY license does not imply endorsement. The BSD license applies to code only; do not read the root `LICENSE` as licensing all package data and documentation.
