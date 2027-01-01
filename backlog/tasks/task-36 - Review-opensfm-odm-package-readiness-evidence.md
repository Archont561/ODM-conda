---
id: TASK-36
title: Review opensfm-odm package-readiness evidence
status: In Progress
assignee: []
created_date: '2026-10-26 20:59'
updated_date: '2026-12-13 16:19'
labels:
  - packaging
  - review
  - opensfm-odm
milestone: m-6
dependencies:
  - TASK-8
type: task
ordinal: 36000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Independently review the deliverables produced by TASK-8 for the opensfm-odm milestone. This task verifies evidence and unresolved restrictions rather than duplicating recipe implementation. Review the pinned ODM fork, Python/NumPy/native extension ABI, relocated imports/entry points and all applicable notices; do not assume the fork is BSD-only. Human release approval, Prefix authorization and actual upload remain separate owner actions.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Review actual installed-prefix functional/relocation and dependency-audit evidence for the declared Linux CPU target, with artifact identities, regressions and limitations linked to the work task.
- [ ] #2 Review exact source/patch/build-script correspondence, dependency source obligations, notices and applicable code/data/model license expressions; resolve blockers or explicitly retain them as open work.
- [ ] #3 Record a maintainer-facing readiness decision and remaining owner/platform conditions. Completing this task does not itself flip executable release flags, publish a binary or certify untested platforms.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Reconcile pinned OpenSfM source, runtime assets, third-party rights and local-only restrictions against actual evidence; do not infer owner or legal approval.

Trace OpenSfM vocabulary and sensor database introductions and contributor records; distinguish evidence of authorship from rights in underlying data.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-10-28 interim research-only evidence and unresolved source/license blockers are recorded in research/open-components-license-review.md; the relevant owner-dispatched native build/fresh retest/limited audit passed, but temporary outputs were removed. No production artifact, comprehensive dependency or source audit, license approval or release decision follows. Prerequisites and acceptance criteria remain unchecked.

2026-10-29: Local research source archives and exact patched tree/asset hashes verified; research audit now checks package identity and critical runtime declarations. Real-package validation of the new audit requires owner dispatch; rights, dependency and ABI review remain open.

2026-10-29: owner-dispatched research run 40848319389 selected all at 7f0e5c5 and passed both local-only builds, installed tests, fresh retests and strengthened audits; outputs were discarded. Production, complete source/notices, rights and ABI review remain open.

Doc-12 consolidates exact OpenSfM local-only source/asset/grant and vmem blockers and build evidence. Rights and actual dependency graph remain unresolved; no distribution approval.

Traced 10,000/64-word vocabulary introduction and rename commits and investigated vmem history, exact sdist file matches and psutil similarity; recorded evidence and unresolved training-data and license questions in research/open-components-license-review.md. Criteria and gates remain open.

Pinned SQLite has 7523 rows: all 3708 lowercased OpenSfM JSON entries match exactly, and 3814 of 3815 added keys and values match historical AliceVision cameraSensors.db b369311; latter contains source fields naming multiple websites and user contributions. Later DroneDB merge script is consistent with this composition but postdates SQLite. Vocabulary training corpus remains unidentified. Record and caveats in research/open-components-license-review.md; rights remain open.

Run 40973960114 completed one Seneca fast-orthophoto scenario after verified vocabularies and SQLite were deleted from the disposable installed prefix; JSON fallback confirmed. No modified package or corresponding-source archive built; modes requiring the vocabularies, cameras outside JSON and source/data rights remain open. See research/odm-fast-orthophoto-prototype.md.

Run 41072814562 used the actual scoped package built from reduced source for successful Seneca; mode guards, JSON fallback and audit passed. Source graph still requires private original, pybind11, vmem and external dependencies; rights and corresponding-source review remain open.

Compared the README-pinned 2017 OpenMVS header against the 2017 OpenSfM header: exact SHA256 match dfc08353c52f141430176453d9fd579965f85dd8973f90232a7a9beb6be61e79. The current pinned header differs; the 2017 and 2021 OpenMVS root LICENSE files both contain AGPLv3 text and have SHA256 0f072d4a0ef59e7f6864bb45629c37417ccef63025b58f4073109d1c830bc55f. See research/opensfm-full-pm1-payload-review.md for bounded comparisons and unanswered review questions. No file-specific grant, source closure or release approval is inferred.

Focused grant review: GitHub reports the two pinned vocabulary Git blob IDs match Mapillary introduction/rename commits; those commits carry a Mapillary BSD-style two-condition root LICENSE (SHA256 541dafb605fb0f23df51c92cd6c8970a4d10d5e7bb7be9e6f91df798d997ec9e), and pinned fork setup.py lists both assets and declares BSD. This is affirmative upstream evidence, not proof of every third-party grant. Training inputs remain unidentified; uncertainty is not proof of infringement or that permission from each input owner is necessarily required. See research/opensfm-full-pm1-payload-review.md. Qualified review and owner decisions remain open.

Reconciled the user-supplied independent review against the pm1 manifest, source-copy logic and overlap scanner in research/opensfm-full-pm1-payload-review.md. Fork AGPL text is present in upstream-LICENSE.txt; no separately named OpenMVS notice was recorded. Independent 3800/3801 sensor result differs from our 3814/3815 and the reviewer code was not supplied, so exact reproduction remains open. Documented precise starts-with normalization and exact value join. A written source offer is not universally the only compliance method. No qualified grant determination or release approval is inferred.

Independent reviewer withdrew their divergent sensor counts and reported exact reproduction of the 3814/3815 count after correcting make-prefix handling and whitespace collapsing; their reimplementation was not supplied. Updated denominator, heuristic limitations and unmatched row in research/odm-sensor-source-overlap.md. Independently checked supplied unmatched key/value against hash-verified pinned inputs; rights and attribution remain unresolved.

Prepared verbatim Mapillary 2019 BSD notice and pinned OpenSfM OpenMVS README as SHA256-verified review materials; neither is asserted sufficient or installed in the discarded pm1 package. Added candidate-specific notice and corresponding-source planning checklist for exact source/patches, assets, final resolved dependency graph and durable owner-reviewed handoff. Sensor, header, vocabulary grants and qualified/owner release decisions remain open; no source archives or binary were published.

Hosted private full-asset notice trial 49130166081 at d668b3b passed build/tests, fresh retest, bounded research audit and exact hashes for the Mapillary BSD text and OpenSfM OpenMVS README; candidate 4bd4ee0e8a83bcd369638adaceee45e27cad74cde2c38a60708c2843fe3dccd4 contained 136 payload files. Package and sources were discarded; zero uploaded artifacts. These conservative notices do not establish grants or source-completeness and no gates changed. See research/opensfm-full-pm1-payload-review.md and metadata-only trial evidence.

Identified exact SQLite bytes in DroneDB/ddb_data commit 0b07fa8 (2022-11-29), before ODM fork import cca015d (2022-12-13): SHA256 45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31, Git blob eae1209623283452e4d9d4d7836d0453d5802b45. The historic data repository root LICENSE contains MPL 2.0; contemporaneous DroneDB generator references moving OpenSfM and AliceVision data and local additions. Identity does not prove generator execution or clear data rights. Reproducible metadata-only script/evidence and limits in research/odm-sensor-source-overlap.md. Qualified review and final source handoff remain open.

Independently reimplemented the 2022 DroneDB generator merge on hash-pinned OpenSfM JSON, historical AliceVision, DroneDB additions and exact target SQLite: 7523 rows, identical rowid order and SQLite logical dump. Added metadata-only replay evidence and tests; no historical execution, original moving-branch identity, byte reproduction, provenance grant or rights claim. DroneDB additions hash 4e08c335d8341e67abdef2db967f95651a7ea02362fc639be3b477040077e610. The disposable notice trial copied the fork AGPL license as well as the old README, but the audit did not hash-check it as an OpenMVS license; preserve context and have qualified review settle final notice.

Reconciled independent replay review: the downloaded generator is hash-verified as reference only and never executed or interpreted; metadata now labels it separately and tests verify tampering is rejected. Strengthened research audit to verify pinned OpenSfM root LICENSE SHA256 for both full/scoped packages, with tampering regression test. This is not an OpenMVS-specific grant or attribution decision; the old discarded trial was not re-audited. Final source-delivery mechanism, qualified license/rights decisions and release gates remain open.
<!-- SECTION:NOTES:END -->
