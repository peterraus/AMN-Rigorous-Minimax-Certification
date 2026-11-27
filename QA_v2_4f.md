# QA v2.4f — independent reproduction and release-candidate validation

**Disposition:** numerical and package-integrity checks passed for this local release candidate. This is not approval to publish or distribute it. The v2.4e directory and ZIP were not modified. No optimizer search, new candidate selection, external publication, or package installation was performed.

## Baseline and protected material

- Project branch: `development/certification-v13`
- HEAD: `2517e08a2cfc701d6dca934ef28a1ba905cd2f88`
- No merge or rebase was in progress. No tracked files were modified; existing untracked workspace artifacts were present before this task.
- Original v2.4e ZIP SHA-256 matched the required value: `defd8c03ee6a441bf435775c2b278192c130082ba88177f14720f965dbe97761`.
- The archived TCAS-I v0.5 manifest (16 files) and the v2.4c research reproduction manifest (102 files) both verified with zero mismatches.

## Environment and clean extraction

- Interpreter: project `.venv/bin/python`, Python 3.14.0; NumPy 2.5.5; SciPy 1.18.1; python-flint 0.9.0; Matplotlib 3.11.2. All imported successfully. No dependencies were installed.
- Host used: macOS 27.2.1, arm64. Matplotlib was set to the noninteractive `Agg` backend and an external temporary cache.
- Extracted the original ZIP into a new temporary directory outside the research archive. ZIP validation found 76 entries including the root directory, 69,018,027 uncompressed bytes, no unsafe paths, symlinks, or duplicate names. The package manifest covers 75 files; 40 saved seed JSON files total 14,610,942 bytes. The extracted package manifest verified.
- The package contains relative inputs and run commands and all required data. No PDF/original article is included. A targeted scan found no credentials, private keys, home/temp paths, or email addresses in the package text; no hidden absolute project path is required for the reproduced commands. This is a targeted technical scan, not a legal review.

## Static checks and tests

- `compileall` syntax check: passed for `src`, `tests`, and `tools`.
- Package unit tests: 12 passed, 0 failed (R-003B synthetic certifier and margin integrity tests).
- Candidate selection provenance audit: passed for binary seed 110 and nonbinary seed 102; it inspected saved records and ran no optimizer.
- Runtime warning: benchmark verification emits SciPy's Sobol warning that its configured sample count is not a power of two. The fixed benchmark verifier and both reproductions completed; this warning did not change certified outputs.

## Fresh reproduction and archived comparison

All runs were executed from the clean extraction using the package's own source files and locked inputs. Newly generated records were written under this package's `outputs/`; archive results were used only by the comparison commands after each fresh calculation.

- R-004: both fixed candidates `certified`, at 128-bit Arb/Acb precision; reference comparator matched all algorithmic/certificate fields and embedded input hashes. The binary result visited 341 cells; the nonbinary result visited 653 cells. Separations use `L_nonbinary - U_binary` at 256-bit Arb precision. Difference ball: `[0.0008595933814148738938158719696795443342607212919882331514182056221005639850 +/- 6.00e-77]`; rigorous lower bound is strictly positive.
- A–D: all eight cases exactly matched archived certificate fields and input hashes; comparator ignored only runtime/CPU/memory/timestamp metadata. A: both `resource_limit` at 1,025 cells, as expected. B and C: both families `resource_limit` at 1,025 cells; strict family separation remains positive, but individual gap targets are not certified. D: both families `certified` (binary 341 cells, nonbinary 653 cells).
- Fresh 256-bit Arb margin records match archived enclosures. A has no strict separation; B, C, and D have strictly positive rigorous separation lower bounds. No midpoint subtraction was used.
- Fresh and archived R-004 records agree in L/U balls, gap, status, cell counts, and input hashes. Only variable runtime metadata was ignored by the official package comparator.

## Files and outputs

The `outputs/` directory contains the independently generated R-004 and A–D records, 256-bit margin results, R-004 separation calculation, and candidate selection audit. These are evidence of the bounded reproduction, not new research claims or optimizer outputs.

## Release safety and remaining gates

- The project has not assigned a code or data/documentation license. MIT and CC BY remain proposals only; no `LICENSE` was added.
- Institutional clearance remains author-reported and has not been independently evidenced here. Confirm it covers the exact package contents and chosen license, and resolve any institutional acknowledgment/DUO requirement.
- Final author approval of the exact package, license and public release is required. Confirm citation/version, repository URL, third-party notices and any sharing/records constraints. No GitHub repository/release, Zenodo deposit, DOI, upload, or external release was created.
- The package reproduces two fixed synthetic candidates and the eight specified ablations. It does not repeat optimization, establish global family separation, or validate hardware performance.
