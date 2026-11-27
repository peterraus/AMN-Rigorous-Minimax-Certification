# GitHub and Zenodo metadata — AMN v1.0.0 draft

**Internal release candidate — not yet published.** No external repository, release, deposit, DOI reservation, or DOI exists.

## Proposed GitHub metadata

- Repository: `amn-r004-ad-reproduction` (suggested, not created).
- Description: `Reproducible Arb certificates for two fixed candidates and eight A–D ablation cases in a synthetic switched-bank model.`
- Topics: `reproducible-research`, `interval-arithmetic`, `arb`, `minimax-certification`, `synthetic-benchmark`, `switched-networks`.
- Release title: `AMN R-004 and A–D Reproduction Package v1.0.0`.
- Tag: `v1.0.0` (only after explicit publication approval).
- Long description: “Source, locked synthetic benchmark inputs, 40 saved candidate-selection records, and fresh and reference records to reproduce Arb interval certificates for two fixed candidates and eight A–D ablations. The package does not rerun candidate optimization, establish global separation over a candidate family, validate continuous-frequency performance, or report hardware measurements. See README.md, REPRODUCE.md, and RELEASE_QA_v1_0_0.md.”

## Proposed Zenodo record

- Resource type: Software.
- Title: `AMN R-004 and A–D Reproduction Package`.
- Version: `1.0.0`, matching Git tag `v1.0.0`.
- Creator: Peter Sjöblom; affiliation: Lund University, MAX IV Laboratory; ORCID `0000-0001-6164-4908`.
- Licenses: BSD-3-Clause for project Python code and CC BY 4.0 for scoped data/documentation as defined in `LICENSE_MATRIX.md`. Select both licenses and verify the scopes; do not accept a single default license for the mixed-license archive.
- Description: use the long description above and retain the model and evidence limits from README.
- Article DOI: none supplied. Add only after the article exists and the identifier/relationship is verified.
- Package DOI: none assigned. Use only the DOI Zenodo actually assigns to the approved v1.0.0 record.
- Funding, URL and publication date: unset pending verified values and approval.
- Citation after publication: Sjöblom, Peter. *AMN R-004 and A–D Reproduction Package* (v1.0.0). Zenodo. DOI `[insert only after assignment]`.

## Publication order after approval

1. Approve the exact file list, both license scopes, metadata and final ZIP hash.
2. Create the repository from the approved package contents. Attach the approved ZIP as a GitHub release asset and compare its SHA-256 with the signed-off sidecar.
3. For a byte-identical Zenodo deliverable, create a Zenodo Software record manually with that same single ZIP file; verify its SHA-256 and select both scoped licenses. Zenodo's manual software workflow requires one compressed source file; mixed-license deposits may list multiple licenses.
4. Do not enable GitHub auto-ingestion for this exact-file workflow unless the author separately approves the additional repository snapshot record. Connected GitHub releases are automatically ingested, and Zenodo may use `.zenodo.json` instead of `CITATION.cff` if both are present.
5. Create GitHub tag/release `v1.0.0` and publish the Zenodo record only after explicit publication approval. Add the actual package DOI to citation metadata only after it is assigned; keep it distinct from any article DOI.

Official workflow references (checked 2026-11-27): [Zenodo manual software upload](https://help.zenodo.org/docs/github/archive-software/manual-upload/), [Zenodo license guidance](https://help.zenodo.org/docs/deposit/describe-records/licenses/), [GitHub release integration](https://help.zenodo.org/docs/github/enable-repository/), and [Zenodo software metadata precedence](https://help.zenodo.org/docs/github/describe-software/).

No publication action is authorized by this metadata draft.
