# Anchored native build dependency capture

[Run 49025544504](https://github.com/Archont561/ODM-conda/actions/runs/49025544504)
verified the original research bundle against its independently anchored
manifest, opened its two packages and read their embedded
`info/recipe/rendered_recipe.yaml`. Contrary to the earlier assumption that no
original build/host dependency identities had been retained, those rendered
recipes contain resolved build and host records. The sanitized
[JSON capture](odm-native-anchored-build-dependencies.json) records package and
embedded recipe hashes and the name, version, build, subdir, filename and SHA256
of each resolved dependency. The payload digest covers the canonical compact
JSON of `packages`, not the formatted wrapper. It was verified after transfer.

| Package | Build records | Host records | Records without SHA256 |
| --- | ---: | ---: | ---: |
| Scoped OpenSfM | 48 | 232 | 0 |
| Dense OpenMVS | 49 | 208 | 0 |

Both embedded records identify rattler-build 0.68.0, GCC/G++ 14.4.0,
binutils 2.46.1, CMake 3.31.11 and Ninja 1.13.2 as selected build packages.
These are package identities, not independently measured compiler execution
or a complete record of build flags. Embedded recipe and patch hashes are
included, but do not cover every external script or source input. OpenSfM's
rendered metadata refers to a local reduced source input; this capture alone
does not make that source available or prove its content. The exact original
build environment variables, flags, paths, host state, all source inputs and
the execution of the captured package records have not been recovered or
verified. Records omit channel URLs to avoid publishing credentials or local
paths; they are an inventory, not a ready-to-replay lockfile. No claim of
source correspondence, rights clearance or reproducibility follows.

## Remaining work

Reconstruct the two clean build/host environments from the captured identities,
checking every downloaded package hash; fail closed on unavailable inputs or
ambiguity. Recover and hash all source and external build scripts, preserve a
sanitized allowlist of relevant flags and environment at build time, and
independently measure compiler and linker versions. Then rebuild twice with the
same verified inputs, run the existing audits and compare complete packages and
ELFs with each other and the anchors. The previous fresh-solve comparisons
remain valid observations but are not controlled rebuilds. Rights and owner
release gates remain separate.

A later [VM report and local follow-up](odm-native-vm-followup.md) distinguish
the correct dense-alternative and reduced-OpenSfM source graphs from the
historical/full graphs. The reported VM run did not finish either package.
