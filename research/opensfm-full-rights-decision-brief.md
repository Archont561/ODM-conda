# Full OpenSfM asset rights: owner/reviewer decision brief

**Status: unresolved; not a legal opinion or release authorization.** Full
OpenSfM assets remain required. Do not silently omit the sensor database or the
BoW/VLAD vocabularies, modify original notice bytes, or mark owner gates passed.

| Asset or input | Evidence already available | Remaining decision/evidence |
|---|---|---|
| 10,000- and 64-word vocabulary | Byte-identical upstream blobs; original project BSD-style root notice and upstream setup package-data declarations are affirmative project-level evidence. Training corpus not identified. | Qualified reviewer/owner assess the scope and authority of the grants and applicable obligations; unknown training provenance is not proof of infringement. Verify and retain applicable notices in the exact final package. |
| JSON sensor/calibration data | Source sensor readme credits original contributor and asserts simplified BSD for the database. | Assess coverage of later contributions and calibration data, attribution and source obligations. |
| SQLite sensor database | Historical byte identity with DroneDB and reproducible row-level source overlap support provenance; no single fact settles rights. | Review exact historical generator/inputs, database grant and notices for the chosen package. |
| Vendored OpenMVS header | The README's BSD assertion references an earlier header; the current header differs and root OpenMVS license is AGPL. | Qualified review of the precise file and revisions, relevant grants, notices and corresponding source. |
| Other compiled and runtime dependencies | Pinned trees, scans and research manifests exist. | Review full final build/host/runtime solve and corresponding-source closure, including vmem and transitive dependencies. |

The full-asset private notice trial
[run 49130166081](https://github.com/Archont561/ODM-conda/actions/runs/49130166081)
verified two conservative notice bytes in a distinct research package. That
artifact was discarded and its `LicenseRef-Unreviewed` status remains. A
matching notice or project-level grant is not proof that all rights and source
obligations are complete. Full evidence and exact hashes are in
`opensfm-full-pm1-payload-review.md`, `opensfm-notices-trial-evidence.json`,
`odm-opensfm-asset-notice-review.md` and `odm-sensor-source-overlap.md`.

## Decision needed

A qualified reviewer and owner must determine whether the evidence and proposed
notices/source satisfy the intended distribution and relevant jurisdictions,
record the rationale for each exact component, and approve each release gate
separately. If evidence is insufficient, obtain authoritative documentation or
replace the particular asset with a separately sourced and functionally tested
one **only after a product decision**; the user's full-payload requirement is
not permission to silently remove assets. Upstream contact remains deferred.
The final candidate must be rebuilt, audited and tested with its exact resolved
lock; no release or Prefix publication is authorized by this brief.
