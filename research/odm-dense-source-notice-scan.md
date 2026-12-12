# Dense alternative: source-header rights triage

**A publication blocker remains; this is not a legal opinion or clearance.**
The pinned dense OpenMVS and Eigen archives were hash-checked locally against
the research recipe, then scanned with `scripts/odm_dense_source_notice_scan.py`.
No archive or binary was uploaded. The [metadata-only results](odm-dense-source-notice-scan-evidence.json)
cover the first 8,192 bytes of regular files with selected C/C++/CUDA suffixes,
not all files or all notices. Marker matches are **not license classifications**:
they can occur in comments, references or permissive notices and can miss other
wording, later text, extensionless headers or non-code assets. The scan does not
identify the compiled inputs, determine rights, or establish complete notices.

| Pinned archive | Regular files | Selected source headers scanned | Headers with `nonprofit` marker |
| --- | ---: | ---: | ---: |
| OpenMVS `0aebb63a` | 485 | 314 | 35 |
| Eigen `7176ae16` | 1,784 | 1,366 | 0 |

The 35 OpenMVS hits are under `ports/siftgpu/source/src/`. Manual inspection of
`SiftGPU.h` and `ports/siftgpu/source/LICENSE` found an express permission for
educational, research and non-profit purposes, with stated notice conditions.
This is a reason for qualified rights review of the exact source distribution,
not a conclusion about every file or how the terms apply. The dense builder
sets `OpenMVS_USE_SIFTGPU=OFF` and limits its CMake subdirectories; that is not
proof that the upstream source archive may be redistributed, nor a complete
compiled-input audit. The previous archive triage identified the separate
SiftGPU license but did not analyze this language. Do not distribute or describe
the full archive as cleared merely because SiftGPU was disabled.

An `all rights reserved` marker is not itself a prohibition: for example,
`apps/InterfaceCOLMAP/endian.h` also has a redistribution grant with
conditions, and Eigen's `MathFunctions.h` also references MPL 2.0. Other
flagged files need individual context and provenance review. The marker
`noncommercial` did not match the SiftGPU notice's different wording, which
illustrates why absence of a hit is not evidence of permission. This scan does
not supersede the existing [bounded source receipt review](tetraflow-source-receipt-review.md).

## Next decisions and work

1. Have a qualified reviewer determine rights and required notices for the exact
   source to be offered, including the SiftGPU subtree; do not infer permission
   from disabling it or remove material without reviewing source obligations.
2. Trace the exact compiled source and included headers, Eigen conditional
   paths, all patches and third-party notices. Verify actual archives and
   corresponding-source delivery for any selected release build.
3. Continue separate OpenSfM asset and provenance, remaining research packages,
   and transitive build/runtime source reviews. Only after owner decisions should
   publishable identities and a final release solve be selected.

A follow-up [subtree review](odm-siftgpu-archive-review.md) also found that the
SiftGPU vcpkg metadata declares `BSD-3-Clause`, while the bundled LICENSE and
35 source files contain the educational/research/non-profit grant wording.
That discrepancy is unresolved and is not a legal conclusion.
