# Full OpenSfM distribution rights review

**Engineering review verdict: not yet cleared for distribution.** This is not
legal advice, a finding of infringement, a complete source offer, an owner
approval, or a decision that any particular external grant is legally required.
The requested first CPU milestone retains both vocabulary assets and all sensor
assets. No release gates or notices were changed.

## Scope and fresh evidence

The assessed source is ODM/OpenSfM commit
`c5328439465e6ace011f39077d1077d7b1cdd65d`, source archive SHA-256
`2bd9ec9ed20c5b426ff2808734e0a8849e2375038e378105f97128e48d704f8e`.
The 21 MB archive was obtained privately, verified against the pinned digest,
and compared locally with the canonical, hash-pinned metadata of the discarded
full pm1 research package from
[run 49117485246](https://github.com/Archont561/ODM-conda/actions/runs/49117485246).
All seven selected files—both BoW/VLAD NPZs, JSON sensor database, detailed
JSON, SQLite database, its README, and calibration YAML—match that historical
manifest in size and SHA-256. Results are in
`opensfm-full-asset-source-review-evidence.json`. The historical package itself
was not available and was not rebuilt, and another notice trial is a **different
package**. Byte matches establish identity, not copyright, grant, complete
corresponding source, or future package provenance.

Reproduce with the exact verified archive stored privately:

```sh
python scripts/opensfm_full_asset_source_review.py \
  --archive /private/opensfm-c532843.tar.gz \
  --manifest research/opensfm-full-pm1-payload-manifest.json
```

The script requires both the source archive's SHA-256 and the canonical manifest
SHA-256. It reads only seven selected tar members; it does not extract or upload
source. It cannot assess compiled extensions, dependencies, licences or any
artifact other than the historical manifest.

## Review findings

1. **Vocabulary assets.** The 10,000-word blob was introduced in
   [c686ad2](https://github.com/mapillary/OpenSfM/commit/c686ad2e8c62664c63115968d86c605c83f8b04a),
   then renamed without changing its Git blob at
   [d8cabec](https://github.com/mapillary/OpenSfM/commit/d8cabec9e8a510d0c1c3a5be97dd8f6657ef09f9),
   which added the 64-word blob. Both are included by upstream `setup.py`, and
   the upstream root licence was a Mapillary BSD-style licence: positive
   project-level evidence. A bounded inspection of pull requests
   [429](https://github.com/mapillary/OpenSfM/pull/429) and
   [466](https://github.com/mapillary/OpenSfM/pull/466), their issue comments
   and PR 429 review comments found no corpus identification. An exact GitHub
   issue/PR search for both “vocabulary” and “train”, restricted to items
   created before 2026-10-28, returned only PR 466 and no issues. This narrow
   search is not proof no other records exist. Unknown training data alone is
   **not proof of infringement or of a need for a particular permission**.
   A qualified reviewer should determine the evidence and obligations needed
   for the intended distribution.
2. **Sensor JSON, calibration and SQLite.** The source sensor README credits
   the initial contributor and asserts simplified BSD for the database; that
   is positive upstream evidence but does not establish a grant for every later
   contribution. SQLite was added in ODM's
   [cca015d](https://github.com/OpenDroneMap/OpenSfM/commit/cca015d1b11c276d1ff61526b0d460f6544c7c7b).
   Existing historical DroneDB byte-identity and input replay evidence support
   a provenance trail, not a conclusive database grant. The owner/reviewer
   should assess database, calibration and downstream notices in context; see
   `odm-sensor-source-overlap.md` and `odm-opensfm-asset-notice-review.md`.
3. **OpenMVS header in OpenSfM.** The pinned `Interface.h` differs from the
   older revision identified by the third-party README's BSD assertion, while
   the historical OpenMVS root licence is AGPL text. Neither statement alone
   conclusively establishes the present header's applicable grant. Preserve the
   exact notices and seek a qualified decision on the actual header, later
   changes, attribution and source obligations.
4. **vmem and dependencies.** vmem's sdist metadata/README and GPL text coexist
   with BSD-style source headers; the historical psutil notice is conservatively
   included in the research package. Existing source similarities are leads,
   not proof of exact provenance or a compatibility decision. Review the actual
   vmem files, independent pybind11 and other inputs, exact build/host/runtime
   solve, and corresponding source and notices.
5. **Notice packaging.** The pm1 historical manifest contained the fork AGPL
   root text and several selected notices, but did not list a separate
   historical Mapillary BSD notice or OpenMVS README. A different private
   full-asset notice trial added and hash-checked those two texts. It was
   discarded and was not a complete rights or source audit. A future final
   package must carry the notices determined applicable, with context so the
   old README is not misrepresented as a grant for the newer header. Preserve
   each upstream notice byte-for-byte; do not treat extra notices as clearance.

## What is needed to close the review

- Qualified reviewer and owner decision on the identified grants, applicable
  jurisdiction, attribution and obligations for the exact selected artifacts.
- A retained exact final lock and source/build/host/runtime inventory, including
  all transitive source and modifications, with a complete corresponding-source
  and notice handoff as determined by that review. Hashes alone cannot establish
  completeness or permission.
- A fresh full-asset candidate, final-identity notice and source audits,
  functional tests and integration validation. Existing private builds and
  metadata do not approve a new candidate.
- Separate owner decisions for each release gate and explicit publication
  authorization. No upstream contact was made; the earlier instruction to defer
  outreach remains in force.

Detailed original evidence is in `opensfm-full-pm1-payload-review.md`,
`opensfm-full-rights-decision-brief.md` and `open-components-license-review.md`.
