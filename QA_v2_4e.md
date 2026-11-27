# AMN open reproduction package QA — v2.4e

## Preflight

- Project root: `ChatGPTforAMN`; branch `development/certification-v13`; expected HEAD `2517e08a2cfc701d6dca934ef28a1ba905cd2f88`.
- No merge/rebase markers. No tracked changes. Pre-existing untracked work directories remain present; the new package is a separate untracked directory.
- The v0.5 archived SHA-256 manifest and its 16 files were verified in the previous administrative pass. R-004/A–D source and result input hashes were recorded in v2.4c's inventories/manifests. This package pass did not rerun any research calculation.
- The institution's clearance is documented as a statement supplied by the author. No written institutional decision was provided or invented. No publication or external distribution occurred.

## Included scope

- Exact R-004 fixed-candidate certifier, shared R-003B Arb certifier, synthetic model/configuration, witness/load generator dependencies, and benchmark protocol/report.
- A–D runner, ablation certifier, 256-bit margin implementation, archived A–D outputs/run manifest, and two directly relevant safe unit test files.
- Both fixed candidate JSON records through the included 40 seed outputs (binary and nonbinary seeds 101–120), the full benchmark report, full R-004 reference output, and all eight A–D reference results.
- Relative package paths preserve the existing `__file__`-relative module structure. No algorithm code was edited. No research paper PDF, third-party article, logo, virtual environment, abandoned attempt, temporary build output or unrelated historical experiment is included.

## Verification performed and limitations

- The package source files were copied from the expected relative project paths. The package manifest records each included file's size and SHA-256; the source provenance notes distinguish the current workspace source snapshot from the historical A–D execution commit.
- 40 seed JSON files are included byte-identically to the source; total size is 14,610,942 bytes. `PROVENANCE.json` maps every copied source/data file: tracked source hashes match the workspace commit, and the fresh R-004 reference result is correctly marked as a pre-existing untracked audit artifact. One margin-test fixture path was adapted as recorded in `TECHNICAL_ADAPTATIONS.md`.
- A targeted scan of package inputs found no credential assignments/private keys, email patterns, home-directory paths or temporary paths. No PDFs or original articles are present. A broader word search for `token` found only the ordinary local variable in `verify_benchmark.py` plus this QA note; no credential value was found. This is a targeted scan, not a full security/legal audit.
- `python3` is Python 3.14.0, but this execution environment lacks NumPy, SciPy and python-flint. No global package installation was attempted. The safe unit-test command was attempted but test collection stopped with `ModuleNotFoundError: flint`; the explicit dependency import probe stopped at missing NumPy. Thus unit tests, module imports, saved-candidate selection audit, R-004/A–D numerical reproduction, and comparison of newly generated values to references were **not run**.
- Python syntax compilation passed for all packaged Python sources, tests and tools. The reference comparison helper passed self-consistency checks for the R-004 and A–D reference files; the archived A–D source output also matched the separately retained audit output on numerical fields. This does not count as a fresh numerical reproduction.
- No candidate optimizer, new certification campaign, benchmark, or scientific test suite was run.

## Rights, security and publishing status

- Author-reported institutional confirmation: software use and publication of project-developed code were confirmed by MAX IV/Lund University. No signed decision was supplied in this task; the precise scope should be documented before release.
- Project license and data/documentation terms remain proposals only; no license is assigned in this package.
- Dependencies are not bundled. The targeted scan did not find unnecessary personal data in the package; author name and ORCID appear only as requested citation metadata. A clean scan cannot establish ownership or permissions.
- Exact package file count/size and the local ZIP SHA-256 are recorded in the adjacent archive-info JSON and `.sha256` sidecar. The ZIP was checked against the package manifest. No GitHub release, Zenodo record, DOI, commit, merge, push, journal submission or external contact was made.
- See `RELEASE_CHECKLIST.md` for outstanding steps. The main outstanding technical gate is to run tests/imports and full fixed-candidate R-004/A–D reproduction in an isolated environment containing the pinned dependencies.
