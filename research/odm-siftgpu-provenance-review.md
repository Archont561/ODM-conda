# SiftGPU subtree: bounded repository history review

**No rights clearance or independent chain of title.** This follows the
[archive notice mismatch](odm-siftgpu-archive-review.md) in the exact pinned
OpenMVS source. The repository history and its commit author metadata are
upstream-reported data, not proof of ownership, original authorship, authority
to relicense, or a license grant.

The SHA256-verified OpenMVS archive was compared with GitHub's non-truncated
recursive tree for [pinned commit `0aebb63a`](https://github.com/OpenDroneMap/openMVS/tree/0aebb63a7dc72f2831615b441fdf2f474d7a0ea0).
The archive has 43 regular files in `ports/siftgpu/`, and the tree has exactly
43 blobs at those paths. Each archive file's locally calculated Git blob ID
matched the corresponding pinned tree blob ID. This corroborates that the
examined files match the specified upstream Git tree; Git blob IDs use SHA-1,
while the full archive is separately pinned by SHA256. It is not a complete
source or build correspondence assessment.

GitHub's commit-file metadata lists all 43 paths as added in
[`565ae5b4`](https://github.com/OpenDroneMap/openMVS/commit/565ae5b4c490b62752c94295b60e0cd00d27fb6e)
(subject “sfm: implement Structure-from-Motion”, author date 2026-04-05 UTC).
The pinned blobs for **42 of 43** files match the blobs recorded in that
commit's file list, including `source/LICENSE`, `source/src/SiftGPU.h` and
`vcpkg.json`. `source/CMakeLists.txt` differs; its GitHub path history also
lists [`b2f21a03`](https://github.com/OpenDroneMap/openMVS/commit/b2f21a032376972dcafc3a402a4618ecd6f35b73)
on 2026-05-13. Matching the introduction blob does not exclude an intervening
change and reversion. The comparison does not determine where any file came
from before its addition to this repository or whether its contributors had
rights to grant different terms.

The port's `vcpkg.json` names `https://github.com/cdcseacave/SiftGPU` as its
homepage; a repository metadata request in this environment returned HTTP 404.
That result does not distinguish a missing repository from access restrictions
and says nothing about the project's provenance or license. No outreach was
performed. The port's BSD label and bundled limited-purpose notice remain
unreconciled; neither one alone establishes the applicable terms. Refer to the
[metadata-only history evidence](odm-siftgpu-provenance-evidence.json) and
[per-file hashes and Git blob IDs](odm-siftgpu-archive-review-evidence.json).

Next, a qualified reviewer should assess verifiable upstream provenance and
all actual grants, the planned source handoff and compiled source closure.
Continue review of the other inputs independently. Do not distribute the full
archive or change release gates merely because these blob identities match.
