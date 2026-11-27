# Release approval checklist — AMN v2.4h

**Current state: locally licensed release candidate; not published.** Complete before any external upload.

## Final review

- [ ] Author approves the exact v2.4h file list and ZIP SHA-256 in the adjacent archive-info/sidecar.
- [ ] Author confirms the named copyright notice `Copyright (c) 2026 Peter Sjöblom` is accurate for every code file licensed by the root `LICENSE`.
- [ ] Author confirms BSD-3-Clause and CC BY 4.0 scopes in `LICENSE_MATRIX.md` cover all intended files and no third-party/excluded material.
- [ ] Confirm institution's reported clearance remains applicable to BSD-3-Clause and this exact package; retain any written clearance/required acknowledgement if available.
- [ ] Resolve employment, grant, collaboration, data-record, and file-sharing restrictions that could affect release.
- [ ] Confirm whether MAX IV acknowledgments/DUO requirements apply and supply exact verified text/identifiers.
- [ ] Review AI-assistance note and accept its accuracy; confirm author retains responsibility and AI is not listed as an author.
- [ ] Review author name, affiliation and ORCID in `CITATION.cff`; it contains no DOI or email.
- [ ] Review GitHub/Zenodo metadata and choose repository visibility, public version, publication date and tag.
- [ ] Check that package dependency versions and python-flint licensing metadata discrepancy are accurately described; no dependency binary is bundled.

## Release execution

- [ ] Approve final archive/checksum and verify remote files match it.
- [ ] Create the GitHub repository only after these approvals; do not commit or push this local worktree as part of this task.
- [ ] If enabling Zenodo auto-archiving, connect the approved repository before making the release, then verify imported contents.
- [ ] Publish a GitHub release and Zenodo record only with separate explicit publication authorization.
- [ ] Record the actual package DOI only after Zenodo assigns it; keep it separate from the article DOI.
- [ ] Update citation metadata only with verified actual identifiers.

No commit, push, external repository, GitHub release, Zenodo deposit, DOI reservation, or upload has occurred.
