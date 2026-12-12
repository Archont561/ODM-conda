# Anchored OpenSfM/OpenMVS research source review

**Status: unresolved for publication.** [Hosted run 49022957520](https://github.com/Archont561/ODM-conda/actions/runs/49022957520)
inspected two exact packages from the previously authorized research bundle.
The runner verified the independently recorded bundle manifest hash and file
hashes before inspection. It used a separately downloaded OpenSfM source archive
whose SHA-256 matched the pinned recipe; all downloaded inputs stayed on the
ephemeral runner. [Evidence](odm-opensfm-openmvs-source-review-evidence.json)
records exact identities, hashes and limitations. No binaries, source archives
or datasets were uploaded by this review.

## Scoped OpenSfM: bounded byte correspondence

The exact bundle package was `opensfm-scoped-odm` 0.5.2 build
`research_opencv413_873e7db_0`, SHA-256
`c4832a6d3a108add017b8915225574ad14890fd771e3d92d6abe28e2d25cdb6e`.
The original pinned OpenSfM archive SHA-256 was
`2bd9ec9ed20c5b426ff2808734e0a8849e2375038e378105f97128e48d704f8e`.

The review compared the installed `opensfm` subtree with that archive:
**102 installed non-native files matched byte-for-byte**. Two expected files,
`dataset.py` and `scoped_runtime_guard.py`, are intentionally modified or added;
the existing scoped audit checked their pinned expected hashes. The eight native
extension modules were counted but not compared to source. No other compared
installed files were missing from or different from the original source. This
comparison does not cover upstream files absent from the installed subtree,
Python dependencies, native extension build equivalence or a complete source
bundle.

The existing scoped research package audit also passed on these exact bytes.
It checks a bounded allowed payload, selected asset and notice hashes, five vmem
source files and a license-file hash, and ELF RPATH. It rejects the scoped-out
vocabulary assets and sensor database. This is useful correspondence evidence,
**not proof of complete notices, rights, source provenance or reproducible native
binaries**. OpenSfM assets still need provenance/terms review, including retained
sensor data; the separately pinned pybind11 and vmem, scoped guard and patch,
source modifications, compiler/toolchain and dependencies need review. The
reduced source archive is not itself a complete corresponding-source offer.

## Dense OpenMVS: package audit, not source correspondence

The exact bundle package `openmvs-dense-research` build
`research_cpucompat_873e7db_3`, SHA-256
`dd559fa89e7712fb133ed1cee89a67fde431dec7d63722c2d3721dd050ea7c4e`,
passed the existing dense **research** package audit. That checks a limited
package payload, five selected notice hashes and relocatable ELF RPATH for both
executables. It **does not compare the native executables to compiled source**,
verify all transitive links or determine authorship and distribution rights.

The TetraFlow alternative's upstream header asserts independent implementation,
but this is not independent provenance clearance. Review the exact pinned source
and Eigen, selected patches and build inputs, and assess remaining third-party
rights and notices; earlier exclusion of named IBFS/TRWS directories does not
establish rights to the rest of the tree or to another source archive. See
[prior TetraFlow review](openmvs-tetraflow-alternative.md).

## Release implications

These results narrow the OpenSfM runtime-source gap and confirm selected package
checks; neither package is cleared for redistribution, and both declare
`LicenseRef-Unreviewed`. Do not elevate the corresponding registry gates or
publish based on these checks. Next, review complete source and notice obligations
for the exact selected sources and native dependency closure, independently
review asset rights and TetraFlow provenance, and have the owner make the
required decisions on final release identities. The other local packages and
external closure remain open as described in the [bundle triage](odm-dense-exact-package-review.md).

A subsequent [native rebuild comparison](odm-native-rebuild-comparison.md) found
that none of the ten complete native files were byte-identical to the anchored
bundle. Nine of ten ELF `.text` sections matched, but the rebuilds did not use
the original build/host dependency identities (later recovered from embedded
package metadata; see [capture](odm-native-anchored-build-capture.md)), so neither the source of the differences nor
controlled reproducibility has been established.

A later [dense-alternative source-header triage](odm-dense-source-notice-scan.md)
identified educational/research/non-profit grant wording in the SiftGPU
subtree of the exact pinned archive. The dense build disables SiftGPU, which
does not by itself clear redistribution of the source archive.

A later [retained-asset notice review](odm-opensfm-asset-notice-review.md)
records the sensor database readme's Simplified BSD statement, the source
setup's BSD metadata and the root AGPL license text. Their applicability to the
retained data and calibration entries requires qualified review.
