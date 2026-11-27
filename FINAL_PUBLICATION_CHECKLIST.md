# Final publication checklist — AMN v1.0.0

**Current state: internal release candidate only. No public release is approved or published.** Complete these items before any external upload.

## Review findings

- [ ] Attach or identify the actual v2.4i referee/release-review findings and verify each stated publication blocker has been resolved in this exact candidate.

## Author and rights approval

- [ ] Peter Sjöblom approves the exact file list and final ZIP SHA-256 recorded in the adjacent `.archive-info.json` and `.zip.sha256`.
- [ ] Author confirms `Copyright (c) 2026 Peter Sjöblom` and `All rights reserved.` are accurate for the 15 Python files covered by BSD-3-Clause.
- [ ] Author approves BSD-3-Clause for project code and CC BY 4.0 for the scoped synthetic data and documentation in `LICENSE_MATRIX.md`.
- [ ] Confirm the reported Lund University/MAX IV clearance remains applicable to this exact package and its licenses; retain any written confirmation/required acknowledgement.
- [ ] Resolve applicable employment, collaboration, funding, data-record, or file-sharing restrictions.
- [ ] Confirm whether MAX IV acknowledgement/DUO requirements apply and provide exact verified text/identifiers.
- [ ] Author approves the AI-assistance/authorship note and public citation metadata.

## Version and metadata

- [ ] Confirm proposed first public version `1.0.0`, Git tag `v1.0.0`, title, description, repository name and visibility.
- [ ] Review `CITATION.cff` and ensure its version is `1.0.0` in the exact public archive.
- [ ] Confirm Zenodo record uses Software resource type, the same version and creators, and both license scopes; do not accept its default single-license value without reviewing the mixed-license scope.
- [ ] Leave publication date unset until actual publication. Add no DOI until Zenodo assigns the package DOI; keep it distinct from any article DOI.

## Freeze and publication

- [ ] Verify final archive SHA-256, manifest, contents and protected research hashes immediately before upload.
- [ ] Create the repository only after all approvals; attach the approved ZIP as the GitHub release asset and verify its SHA-256.
- [ ] For identical deliverables, manually upload that same single ZIP to a Zenodo Software record; verify its SHA-256 and both license scopes. Avoid auto-ingestion unless the separate repository snapshot is also explicitly approved.
- [ ] Create GitHub tag/release `v1.0.0` and publish the Zenodo record only after separate explicit publication approval.
- [ ] Record the actual package DOI and update citation metadata only after Zenodo assigns it.

## Copy-ready approval statement (not yet approved)

> I, Peter Sjöblom, approve public release of `amn_open_reproduction_v1_0_0_rc.zip`, SHA-256 `[insert verified final SHA-256]`, under BSD-3-Clause for project-developed Python code and CC BY 4.0 for the data and documentation scopes listed in `LICENSE_MATRIX.md`. I have reviewed the file list, attribution, metadata, scientific limitations and institutional requirements.
>
> Approval date: `[date]`

This is a template only. It has not been signed or submitted. No commit, push, repository creation, upload, Zenodo deposit, or publication has occurred.
