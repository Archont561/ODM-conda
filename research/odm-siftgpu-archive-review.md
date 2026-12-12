# Pinned OpenMVS SiftGPU subtree: metadata and notice mismatch

**Unresolved source-distribution issue, not a legal decision.** The dense
OpenMVS recipe pins archive SHA256
`4701b4490c8036bc548f23b949d871bd2c133386051aad051d1f3de912b26014`.
A locally verified archive inventory identified **43 regular files** under
`ports/siftgpu/`. The [metadata-only evidence](odm-siftgpu-archive-review-evidence.json)
records their names, sizes, hashes and literal phrase matches; no source archive
or binary is retained in this repository.

The bundled `ports/siftgpu/vcpkg.json` declares `BSD-3-Clause`. In contrast,
`ports/siftgpu/source/LICENSE` and 35 source files contain wording granting
permission for **educational, research and non-profit purposes**, subject to
notice conditions. The `portfile.cmake` installs that `LICENSE` as the port's
copyright file. These observations identify an apparent metadata/notice
mismatch; they do **not** establish whether the metadata is correct, whether
there are other applicable grants, or what redistribution is legally permitted.
Do not replace the notice with the vcpkg label or treat the label as clearance.

The literal phrase did not occur in seven files: the portfile, two CMake files,
three `LiteWindow` source/header files and `vcpkg.json`. Absence of the phrase
is not proof those files have a different grant or that they may be
redistributed. The inventory does not inspect ownership history, all notice
wording, dependencies or the rest of the archive. The dense builder disables
SiftGPU, but whether any final corresponding-source offer includes this subtree
and whether omission is appropriate require independent review; binary build
selection does not clear source-archive distribution.

To reproduce locally with the pinned original archive:

```sh
pixi run --frozen python scripts/odm_siftgpu_archive_review.py --openmvs /private/openmvs.tar.gz
```

The tool verifies a private bounded snapshot and hashes the subtree files. It
matches a literal phrase, not legal meaning or complete license terms. This
extends the [broader header triage](odm-dense-source-notice-scan.md), and does
not approve the full OpenMVS archive, its Eigen input, or any release gate.

## Recommended next work

- Have a qualified reviewer reconcile the declared port metadata with the
  bundled notice and contributor provenance, and decide how to lawfully supply
  the actual corresponding source. Do not seek or assume new permission here.
- Independently establish compiled-source closure and verify a candidate source
  handoff before choosing any exclusion; inspect remaining third-party files.
- Complete OpenSfM assets and provenance and the other exact package/source
  reviews; retain owner-controlled gates until all decisions and tests exist.

A further [bounded Git history review](odm-siftgpu-provenance-review.md)
matched all 43 archive files to the pinned upstream Git tree. It does not
resolve the source's earlier provenance or the notice/metadata discrepancy.
