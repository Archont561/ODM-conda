# Full OpenSfM pm1: metadata-only payload record

**Research only; not publishable, legal clearance, complete source offer or a
controlled reproducible build.** [Hosted run 49117485246](https://github.com/Archont561/ODM-conda/actions/runs/49117485246)
built a distinct full-asset OpenSfM 0.5.2 OpenCV 4.13 research package from
revision `33fb31279fd52467f67b7145da48a93da8d09688`. It passed its package tests,
a separate fresh retest and the existing bounded payload/RPATH audit. Its build
string was `research_opencv413_pm1_873e7db_5` and package SHA256 was
`79f98f17e8d517d3cd9a22c7c77209e8e2b54dba5990286c69d318f17a74703f`.
This is **not** the discarded earlier `research_opencv413_873e7db_5` package
SHA256 `bac1ea6fda5c1ca92b20b9d616f12e6b48849c23a5c812fda3525cce22b3faa9`.
Differences in build labels or hashes cannot explain or establish the causes of
native drift, nor do they show reproducibility. The candidate and sources were
discarded; no binary, source or dataset artifact was uploaded.

The [manifest](opensfm-full-pm1-payload-manifest.json) contains **only** member
paths, byte sizes, SHA256 hashes, a minimal type marker, package identity and
test results: 134 payload files (eight ELF) and nine `info` files. It was
transferred as compressed, metadata-only GitHub annotations; the SHA256 of its
canonical compact sorted JSON is
`5ad9d1c89a8f7ba7f23ecd92ffa841e7b844d3cb634d2f260c81991c30c68201`.
The pretty-printed file itself has a different hash; the regression test
reconstructs and verifies the canonical digest. This records what the temporary
runner observed, not a separately retained binary or source bundle.

## What the candidate contained

The manifest records both pinned vocabulary files, `sensor_data.json`,
`sensor_data.sqlite`, `sensor_data_detailed.json`, `sensor_data.readme.txt` and
`camera_calibration.yaml`. It records five `vmem` Python files, not a compiled
vmem extension. Eight files appear under `share/licenses/opensfm-odm/`: root
OpenSfM and packaging texts, AKAZE, VLFeat, pybind11, vmem, psutil and the sensor
data readme. No `openmvs-Interface-README.txt` or `README.opensfm` appears among
the payload paths; this is a fact about **this candidate**, not by itself a
conclusion about the applicable notice or the completeness of obligations.
The research audit verifies selected notice hashes and RPATH; RPATH restrictions
do not prove all dependencies are external or that static code is absent.

The builder's tests include a SQLite check, both vocabulary array loads and one
BoW nearest-neighbour lookup. These do not demonstrate a full image matching
workflow, VLAD retrieval, all OpenSfM features or ODM integration. The build used
a fresh solve, not the original build/host lock; its path, dependency and
compiler state do not establish a controlled reproduction of any prior build.

## Vendored OpenMVS header follow-up

For the pinned OpenSfM source, `opensfm/src/third_party/openmvs/Interface.h`
has SHA256 `9c54cc61541271977f321e68e76dfcc8e765cc16c91330f550a606ffd4ad7dc4`.
Its bytes match [Mapillary OpenSfM `bb804ad32acb`](https://github.com/mapillary/OpenSfM/commit/bb804ad32acbc5a4517e6752e4e24074f5058aa9)
and match [OpenMVS `17360bf3a72a`](https://github.com/cdcseacave/openMVS/commit/17360bf3a72a5cad41920c6170e0df0906c5579e)
except the latter has one additional trailing newline (SHA256
`4ce4678dcd84672d886f5e7e66546e84167cef8d5740528a2678194c193e9f31`).
The root LICENSE at that OpenMVS revision contains AGPLv3 text, while the
OpenSfM third-party README states BSD and names an older different revision.
These comparisons establish bounded byte correspondence, not authorship, a
complete history, the actual applicable grant or redistribution permission.
Qualified review must determine the exact notice and source obligations.

### Earlier README-pinned header comparison

The fork's `README.opensfm` names OpenMVS revision
[`a3b360016660a1397f6eb6c070c2c19bbb4c7590`](https://github.com/cdcseacave/openMVS/tree/a3b360016660a1397f6eb6c070c2c19bbb4c7590)
and states BSD. At that revision, `libs/MVS/Interface.h` is 13,749 bytes,
SHA256 `dfc08353c52f141430176453d9fd579965f85dd8973f90232a7a9beb6be61e79`;
it is byte-for-byte identical to the header in the OpenSfM tree at
[`77d21a4396a5e8c046ed495eb8744b27ec59acc6`](https://github.com/mapillary/OpenSfM/commit/77d21a4396a5e8c046ed495eb8744b27ec59acc6).
The current pinned OpenSfM header is 21,818 bytes and is **not** the same file
as that older header. OpenSfM's path history includes later updates, including
`bb804ad32acb`. The root OpenMVS `LICENSE` at both the README-pinned 2017
revision and the 2021 revision above contains AGPLv3 text; both root license
files have SHA256 `0f072d4a0ef59e7f6864bb45629c37417ccef63025b58f4073109d1c830bc55f`.
These bounded comparisons establish that the README's version identifies an
older matching header, not the version now shipped as source input. They do not
resolve any file-specific or separate grant, identify all copyright holders, or
prove how much header code enters a compiled binary. Reviewers should determine
whether a separate BSD grant covers the old and later versions, the source and
notice treatment for the actual compiled header, and the evidence supporting
that determination. No upstream contact or authorization is implied.

## Next steps

Review the header grant and source handoff, full sensor and vocabulary rights,
vmem, dependency closure and notices. The specific questions below remain open;
no response or approval is recorded for any of them.

| Input | Evidence to review | Decision needed before distribution |
| --- | --- | --- |
| OpenMVS `Interface.h` | Pinned header hashes and historical comparisons above; `README.opensfm`; relevant upstream grants | What grant covers each version actually compiled, which notice and corresponding source must be provided? |
| Sensor SQLite, JSON and calibration | [Asset notice review](odm-opensfm-asset-notice-review.md) and [SQLite overlap](odm-sensor-source-overlap.md) | What grants cover the initial and later contributions, including SQLite-only rows and calibration; what attribution and source apply? |
| Both vocabularies | [Vocabulary history](open-components-license-review.md#opensfm-asset-and-vmem-provenance-leads-2026-10-29), hashes in the manifest | What were the training inputs, and what evidence authorizes redistribution of each trained asset? |
| OpenSfM, vmem and dependencies | [Git scan](odm-opensfm-git-license-scan.md), [vmem evidence](open-components-license-review.md#vmem-provenance-follow-up-2026-10-28), exact final solve | Which grants apply, which notices must ship, and what is the complete corresponding-source and modification handoff? |

If acceptable evidence cannot be obtained, a replacement must be separately
sourced, reviewed and functionally tested; a scoped package is a different
product decision, not an automatic substitute for the requested full assets.
Build a new production identity only when source and owner decisions support
it; retest the final exact artifacts in fresh/relocated prefixes and ODM
integration, then obtain separate owner gate and publication approvals. The
captured metadata does not change any gate.
