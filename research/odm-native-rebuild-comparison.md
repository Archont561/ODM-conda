# Native research rebuild comparison

**Result: byte-for-byte reproduction is not established.** [Run 49024262510](https://github.com/Archont561/ODM-conda/actions/runs/49024262510)
verified the anchored research bundle, then separately rebuilt and retested the
scoped OpenSfM OpenCV 4.13 and dense OpenMVS research packages from their
pinned recipes. Their bounded research package audits passed. The rebuilds used
fresh dependency solves, so this is not a controlled same-input reproducibility
test. A subsequent [capture](odm-native-anchored-build-capture.md) recovered the
original packages’ embedded resolved build/host identities and hashes; those
records have not yet been validated as replayable environments. The
candidate archives and source inputs were discarded, and no artifacts were
uploaded. Exact package and ELF hashes are in [sanitized evidence](odm-native-rebuild-comparison-evidence.json).

| Candidate | Complete native files byte-identical | ELF `.text` sections byte-identical | Runtime dependency *specifications* equal |
| --- | ---: | ---: | --- |
| Scoped OpenSfM | 0 of 8 | 7 of 8 | yes |
| Dense OpenMVS | 0 of 2 | 2 of 2 | yes |

The OpenSfM exception with a different `.text` section was `pyfeatures`. Both
OpenMVS executables and all eight OpenSfM extensions differed as complete ELF
files. The original and rebuilt Conda package hashes also differed. Equal
`.text` only means that one section's bytes match; it does not prove that other
sections, linked libraries, runtime behavior, complete binaries, source
correspondence or rights match. Different bytes do not by themselves prove an
error or identify a cause. The cause is **unknown**; no claim is made that paths,
timestamps, toolchain, dependencies, nondeterminism or code changes caused it.
The declared runtime specs matching is not a comparison of the resolved build,
host or runtime package identities.

A previous [run 49023261037](https://github.com/Archont561/ODM-conda/actions/runs/49023261037)
also rebuilt these packages and found 0/8 and 0/2 complete native files matching;
it did not compare `.text`. These are separate rebuilds and their package hashes
are not interchangeable with the anchored bundle or with each other. No native
source/rights or publication approval follows from either run.

## Next steps

For a future release candidate, retain and independently anchor the *exact*
build and host dependency locks, compiler and linker identities, source inputs,
patches, build flags, relevant environment and source-date settings. Rebuild in
controlled clean prefixes and compare the complete ELF files; if they still
differ, use bounded, sanitized section and toolchain diagnostics to determine
why. Then validate the exact final stack and complete corresponding-source,
third-party rights and notices review. Do not overwrite existing identities or
change release gates merely because build labels or selected sections match.
