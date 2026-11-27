# RELEASE_QA_v2_4h — local licensed release candidate

**Status:** licensed local release candidate, not yet published. No commit, push, optimization campaign, new certification, GitHub repository/release, Zenodo deposit, upload, or DOI reservation was made.

## Source baseline and copy

- Project root branch/HEAD: `development/certification-v13` / `2517e08a2cfc701d6dca934ef28a1ba905cd2f88`.
- Source: AMN v2.4f local release candidate; source ZIP SHA-256 `2e70dde14990b2d0c15afe1a483989e411c40e88035ea03968d41e9633ff15e8`.
- The v2.4f candidate manifest and ZIP verified before copy. 82 original files were copied byte-identically before edits. The separate v2.4f and v2.4g materials remain unchanged.
- TCAS-I v0.5 checksum manifest (16 items) and the protected v2.4c research-reproduction manifest (102 items) had zero mismatches.

## Licensing and documentation applied

- BSD-3-Clause is included as root `LICENSE`, scoped only to the 15 Python source/test/tool files. Notice: `Copyright (c) 2026 Peter Sjöblom`; `All rights reserved.`
- CC BY 4.0 applies to project-developed synthetic data/result records and reproduction documentation per `LICENSE_MATRIX.md` and its canonical legal-code URL. No CC0 was applied.
- The old MIT proposal was replaced by `LICENSING_STATUS.md`. The author reports that Lund University clearance covers BSD-3-Clause and publication of project code; the archive contains no independent written institutional clearance document.
- README now identifies v2.4h, summarizes the passed v2.4f tests and clean-extraction reproduction, and includes a cautious AI-assistance/authorship note.
- `CITATION.cff` identifies version `2.4h-rc`, includes no DOI and omits a single package-wide license value because the package has separate code and content licenses.
- Python source, benchmark configuration, archived reference files and generated numerical records were hash-identical to v2.4f. The README/CFF/release metadata/checklist/license documentation changed; no scientific result or algorithm source changed.

## Verification

- Python syntax: 15/15 `.py` files compile in memory.
- Safe unit tests: 12 passed, 0 failed.
- Environment: Python 3.14.0, NumPy 2.5.5, SciPy 1.18.1, python-flint 0.9.0. No packages installed.
- The 40 seed JSON files remain present and hash-identical. Their total is 14,610,942 bytes.
- All 51 protected numerical/configuration JSON files in source results, benchmark configuration, references and v2.4f outputs remained hash-identical.
- R-004 and all eight A–D cases were not rerun in v2.4h. Their prior clean-extraction results and 12-test pass are documented in `QA_v2_4f.md` and have not been altered.
- Security scan of the final ZIP: no email addresses, private key markers, credential/token assignments, absolute paths into user home or temporary directories, PDFs, original articles, or dependency binaries found. `CITATION.cff` intentionally contains author name, affiliation and ORCID; no email is present. This targeted scan is not a general security/legal certification.
- python-flint licensing discrepancy is documented without choosing a version: upstream 0.9.0 README says LGPL v2.1+ for FLINT/Arb; the locally installed distribution metadata reports `MIT AND LGPL-3.0-or-later` and lists component license files. No python-flint/FLINT binaries are bundled.
- The new manifest and ZIP were verified against one another. Exact final entry count, uncompressed bytes, ZIP bytes and ZIP SHA-256 are recorded in the adjacent `.archive-info.json` and `.zip.sha256` files. Those sidecars are outside the ZIP to avoid a self-referential checksum.

## Limitations and publication gates

This package concerns a synthetic model, two fixed candidates, the specified three frequencies and closed load domain. It does not certify global family separation, continuous-frequency performance, hardware behavior or component tolerances. No fresh optimizer search was run.

The local license selection reflects the author's stated approval in the v2.4h instruction; it is not public-release approval. Before publication, complete `RELEASE_APPROVAL_CHECKLIST.md`, approve the exact final hash and metadata, resolve any institutional acknowledgement/DUO or rights documentation requirements, and authorize external publication separately. No DOI exists. The package DOI must be distinguished from any future article DOI.
