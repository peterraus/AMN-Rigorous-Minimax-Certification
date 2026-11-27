# Release QA — AMN v1.0.0

**Status: RELEASE CANDIDATE — NOT YET PUBLISHED.** This is an internal version-coordination copy. No repository, release, Zenodo record, DOI, upload, commit, merge, or push was created. No optimization or certification was run.

## Baseline and provenance

- Branch and source snapshot: `development/certification-v13`, commit `2517e08a2cfc701d6dca934ef28a1ba905cd2f88`.
- Source package: v2.4h candidate ZIP, SHA-256 `cc6d6c7bd7420a2d3a2c3cf71b674a2294ecb20a08e2bc49f5dcc102bd579ea5`.
- The v2.4h directory was copied byte-for-byte before this candidate's metadata and release-document changes. The original v2.4h directory and ZIP were not edited.
- Historical v2.4f tests and reproduction are documented in `QA_v2_4f.md`; these were not represented as new certification in this version update.

## v2.4i review input

The workspace was searched for a separate v2.4i referee/release-review report, but none was found. The supplied v2.4i task text is not itself the referee findings. Therefore the exact two reported blockers could not be cross-checked against their source. This candidate completes the requested version alignment and preserves the rights/author-approval gates; publication must remain on hold until the v2.4i findings are supplied or independently confirmed as resolved.

## Version, licensing, and scope

- `CITATION.cff`, README, licensing documents and prepared GitHub/Zenodo metadata identify the proposed public version as `1.0.0` / tag `v1.0.0`. No DOI or publication date is claimed.
- BSD-3-Clause remains scoped to project-developed Python code. CC BY 4.0 remains scoped to the listed synthetic data and documentation. Third-party dependency licenses are not reissued; see `LICENSE_MATRIX.md` and `requirements.txt`.
- The author reports institutional clearance covering BSD-3-Clause. No written institutional clearance is included in this package; applicability, acknowledgement/DUO, employment, and records requirements remain author/institutional checks in `FINAL_PUBLICATION_CHECKLIST.md`.
- No research result, certified interval, benchmark, model, or computational source was edited.

## Verification record

Checks completed against this exact candidate; final archive hashes and byte counts are recorded in the adjacent archive-info sidecar and SHA-256 file so the ZIP does not hash itself:

- Manifest: 86 payload files; directory verification passed.
- Python syntax: 15/15 files passed without executing code.
- Unit/regression tests: 12/12 passed (9 certifier-focused unit cases and 3 margin-integrity cases); no optimization, reproduction, or campaign was run.
- Code identity: all 15 Python files byte-identical to v2.4f.
- Protected research/result identity: 51 files byte-identical to v2.4h (50 JSON records, including R-004/A–D, plus the benchmark report in Markdown).
- Seed files: 40 JSON files, 14,610,942 bytes, all byte-identical to v2.4h.
- License file: byte-identical to v2.4h. No credentials, private local paths, PDFs, wheels, virtual environments, or Git metadata were found.
- ZIP structural checks, manifest comparison, and `git diff --check`: run after packaging; outcomes recorded in the adjacent archive sidecar. No test result is inferred from historical QA.

## Release contents and remaining gates

The release package contains the candidate source, manifest, scripts, tests, synthetic records and release documentation. The final ZIP SHA-256 and byte counts are supplied in adjacent sidecars. Public release remains blocked on explicit author approval of that exact ZIP/hash, final review of rights and metadata, and any required institutional confirmation. `FINAL_PUBLICATION_CHECKLIST.md` contains the approval template and publication gates.
