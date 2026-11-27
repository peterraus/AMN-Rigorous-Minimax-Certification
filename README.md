> **AMN v1.0.0 RELEASE CANDIDATE — NOT YET PUBLISHED.** Local candidate only; no public repository, release, or deposit has been created. See `RELEASE_QA_v1_0_0.md` and `FINAL_PUBLICATION_CHECKLIST.md`.

# AMN open reproduction package (proposed public version 1.0.0)

This folder is a self-contained preparation copy for reproducing the archived R-004 continuous-load minimax certificates for two fixed candidates and the eight A–D ablation records. The model is synthetic. No component optimization is part of the reproduction commands.

The locked benchmark has three banks, six binary switches (64 switch states), frequencies 0.9, 1.0 and 1.1 GHz, and the closed load domain `|w| <= tanh(0.25)`, `w=(Z-50)/(Z+50)`. It is a model-based result, not a hardware measurement.

| Fixed candidate | Saved seed | Normalized vector |
|---|---:|---|
| Binary | 110 | `[0.11570036971667441, 0.7666638263826737]` |
| Nonbinary | 102 | `[0.0015226227801600212, 0.844168966870018, 0.9292587389296059, 0.6636193080399604, 0.311842212873653]` |

## Scope and limits

- R-004 reruns interval certification for binary seed 110 and nonbinary seed 102.
- `tools/audit_candidate_selection.py` reads and validates the 40 saved optimizer outputs and confirms the two selected seeds against the benchmark report; it does not run an optimizer.
- A–D reruns variants A, B, C and D for both fixed candidates (eight cases total).
- The 40 binary/nonbinary seed JSON files (seeds 101–120 per family) are included so a reader can audit the documented selection of the fixed candidates. They are prior optimizer outputs; the package does not rerun candidate search.
- The package does not establish global separation over either candidate family, continuous-frequency behavior, or hardware performance. The results concern two fixed candidates, a synthetic passive model, the specified three frequencies, and the closed load domain. No hardware measurements are included.
- Reference outputs are in `reference_results/`. Runtime, CPU, memory, and timestamps may vary. Compare rigorous Arb values, statuses, witnesses, cell counts and input hashes using `tools/compare_reference.py`.

## Quick start

Use Python 3.14.0 and the exact numerical dependency versions in `requirements.txt`. Create a virtual environment and follow [REPRODUCE.md](REPRODUCE.md). No packages are bundled. In the v2.4f clean-extraction validation, all 12 package unit tests passed and fresh R-004 plus all eight A–D cases matched the archived algorithmic records. See [QA_v2_4f.md](QA_v2_4f.md) for evidence; this v1.0.0 candidate changes release/version documentation only and does not rerun certification. The v2.4h licensed candidate is preserved unchanged.

The author reports that Lund University clearance covers BSD-3-Clause and publication of project code; no written institutional clearance is included. This local v1.0.0 candidate keeps BSD-3-Clause for project-developed Python code and CC BY 4.0 for the scoped synthetic data and reproduction documentation. See [LICENSE](LICENSE), [LICENSE_MATRIX.md](LICENSE_MATRIX.md), and [LICENSING_STATUS.md](LICENSING_STATUS.md). Public release remains pending the approvals in [FINAL_PUBLICATION_CHECKLIST.md](FINAL_PUBLICATION_CHECKLIST.md).

## Contents

- `src/04_Simulations/switched_bank_v09/`: exact benchmark, model, certification, ablation, candidate and archived result inputs, preserving the relative layout expected by the existing scripts.
- `reference_results/`: archived fresh R-004 and A–D outputs for result comparison.
- `tests/`: safe unit tests from the project sources; the margin test uses a package-relative reference-data path (see `TECHNICAL_ADAPTATIONS.md`).
- `TECHNICAL_ADAPTATIONS.md`: records the test-fixture path adjustment and new package utilities; research algorithms are unchanged.
- `docs/`: ablation interpretation and margin-integrity documentation.
- `LICENSE` and `LICENSE_MATRIX.md`: BSD-3-Clause for Python code, CC BY 4.0 for scoped project data/documentation.
- `RELEASE_METADATA_DRAFT.md` and `GITHUB_ZENODO_METADATA_DRAFT.md`: proposed GitHub/Zenodo descriptive fields, without repository URL or DOI.
- `RELEASE_QA_v1_0_0.md` and `FINAL_PUBLICATION_CHECKLIST.md`: local v1.0.0 validation and remaining publication gates.
- `RELEASE_QA_v2_4h.md` and `RELEASE_APPROVAL_CHECKLIST.md`: historical v2.4h review records; the latter is superseded by `FINAL_PUBLICATION_CHECKLIST.md` for this v1.0.0 candidate.
- `tools/`: package-manifest verification and numerical-result comparison helpers.
- `manifest.json`: byte size and SHA-256 for each package file except the manifest itself. Recreate with `python tools/create_manifest.py` and verify with `python tools/verify_manifest.py`.

No original research articles, journal PDFs, institution logos, `.git` directory, virtual environment, temporary build products, or abandoned attempts are included.

## Licenses and AI assistance

Code, data, and documentation have separate scopes. The root `LICENSE` applies to Python code only; see `LICENSE_MATRIX.md` for CC BY 4.0 scopes and exclusions.

OpenAI ChatGPT was used as a technical and editorial assistance tool during the broader AMN manuscript and reproduction workflow, including code/test troubleshooting, package preparation, and drafting/review support. AI is not an author and is not credited with authorship. Peter Sjöblom is responsible for the code, data, interpretations, conclusions, and final wording. The certified records were produced by the documented scripts; no new AI optimization search was run.

## Provenance and citation

Source snapshot commit: `2517e08a2cfc701d6dca934ef28a1ba905cd2f88`; project branch at preparation: `development/certification-v13`. Historical execution metadata for A–D records an earlier code/run commit; provenance and input hashes are documented in [PROVENANCE.md](PROVENANCE.md). Citation metadata is in `CITATION.cff`; no DOI or repository URL is claimed.
