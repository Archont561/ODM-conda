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

## Focused review of asset grants and notices

This is an engineering evidence assessment, not legal advice or a finding that
any particular permission is legally required. It concerns the exact fork
`c5328439465e6ace011f39077d1077d7b1cdd65d` and the discarded pm1 candidate.

### Vocabulary: affirmative upstream evidence and limits

The 10,000-word vocabulary's Git blob ID `0e600eef552c30fdb3ed0504d47c3188c370201a`
appears under its original name at [introduction commit c686ad2](https://github.com/mapillary/OpenSfM/commit/c686ad2e8c62664c63115968d86c605c83f8b04a)
and under its current name at [d8cabec](https://github.com/mapillary/OpenSfM/commit/d8cabec9e8a510d0c1c3a5be97dd8f6657ef09f9).
The 64-word vocabulary's Git blob ID `a48ec10b76d81efd2ceffa2da63bb723a47022f2`
appears at d8cabec. GitHub reports the same respective blob IDs and sizes at
the pinned ODM fork. The earlier commits' root [LICENSE](https://github.com/mapillary/OpenSfM/blob/d8cabec9e8a510d0c1c3a5be97dd8f6657ef09f9/LICENSE)
contains a Mapillary copyright and two-condition BSD-style redistribution
terms (SHA256 `541dafb605fb0f23df51c92cd6c8970a4d10d5e7bb7be9e6f91df798d997ec9e`).
The pinned fork's [setup.py](https://github.com/OpenDroneMap/OpenSfM/blob/c5328439465e6ace011f39077d1077d7b1cdd65d/setup.py)
lists both NPZ files as package data and declares BSD. This is **affirmative
project-level evidence**, stronger than merely finding filenames in a tree,
that must be weighed in evaluating the model assets' terms. Git blob identity
is a source-control identity comparison; the package manifest separately
records SHA256 for the shipped assets.

There are limits: the pinned ODM fork states its own changes are AGPLv3, its
root LICENSE is AGPL text, and the old upstream grant does not by itself prove
who held every right in training inputs or resolve every applicable obligation.
The reviewed PR descriptions and bounded search did not identify the training
corpus. Unknown training inputs are a provenance uncertainty, **not proof**
that a model is infringing, that permission from every input owner is necessarily
required, or that a license grant cannot apply. Assess the scope and authority
of the upstream grant, relevant jurisdictions and any obligations with qualified
review; use a replacement only if that assessment or owner policy requires one.
The pm1 manifest has no separately named Mapillary BSD notice; it does not
record the contents of every other notice, so it cannot establish whether that
exact text appeared elsewhere. Verify this against the actual final package and
supply notices determined to be applicable.

### Sensor data and header: decision assessment

The sensor README's simplified-BSD statement is direct positive evidence for
the database it describes, not a guarantee about every later component. The
fork [added SQLite in 2022](https://github.com/OpenDroneMap/OpenSfM/commit/cca015d1b11c276d1ff61526b0d460f6544c7c7b);
the documented AliceVision overlap is substantial, but does not prove copying,
protection of individual facts or that site labels are rights holders. A later
[historical identity comparison](odm-sensor-source-overlap.md#historical-dronedb-identity-follow-up)
found the exact SQLite bytes in DroneDB's data repository before the ODM import;
that repository included MPL 2.0 text and a contemporaneous generator referenced
OpenSfM and AliceVision inputs. An offline replay matched all rows, insertion
order and the logical dump using the pinned comparison inputs, but does not
prove historical execution or branch versions. This strengthens the provenance
trail, not a conclusive grant. Review
the database as a whole, actual lineage, attribution and applicable law before
a release decision; do not assume that an overlap is a license violation.

For `Interface.h`, the old README's BSD assertion is positive evidence, and
the upstream root AGPL text is competing context; neither determines the
file-specific grant. The current header differs from the 2017 version referenced
by that README. Assess the authority and scope of the assertion, the later
changes and the header's contribution to the final binaries, then determine
notices and source obligations. No automated check here resolves this question.

## Reconciliation of independent review

An independent review supplied by the owner examined PR #125 head `a198cb3`
and reached a not-ready-to-distribute verdict. This is our assessment of its
claims, **not** a statement that the independent reviewer has accepted these
corrections. Its reported reproductions are reviewer claims; the reviewer's
scripts were not provided, so differing methods cannot yet be rerun side by side.

- **AGPL notice:** the review correctly identifies no separately named OpenMVS
  notice in this payload, but also says no AGPL text was shipped. That latter
  statement conflicts with the manifest's `upstream-LICENSE.txt` SHA256
  `20b067f86de375aae6db0f283ab2e65de24d537733b89bd58432c101259d84cf`,
  copied from the fork's AGPLv3 root LICENSE. Its presence does not settle the
  header's grant or all required copyright/attribution notices.
- **Sensor comparison:** the reviewer subsequently withdrew their earlier
  3,800/3,801 and 7,509-key figures and reported exactly reproducing all our
  figures from hash-matched inputs, after correcting their make-prefix and
  whitespace normalization. This is a reviewer-reported reproduction; their
  reimplementation was not supplied. Our scanner rejects lowercase key
  collisions, records 7,523 normalized SQLite keys, and uses the starts-with
  construction and exact key/value comparison documented in the
  [overlap review](odm-sensor-source-overlap.md#reproduce-locally), not a general
  containment join. The reported count discrepancy is resolved; different
  normalization and duplicate policies can still change results. Matching
  does not prove copying, an applicable grant or infringement.
- **Source handoff:** `SOURCE.txt` expressly says local research only, and the
  disposable package was not a corresponding-source distribution. A complete
  source-compliance plan for the final actual distribution remains needed. Do
  not assume every GPL/AGPL distribution requires a *written offer*: available
  compliance mechanisms depend on the applicable license, facts and delivery
  method. Map each included work, patch, build/install material, dependency and
  its applicable obligations with qualified review. The Ceres-config patch
  modifies OpenSfM CMake files; it is not itself a patch to Ceres source.
- **Notices:** the manifest records the eight named notices and a sensor readme
  copied twice, including as `sensor-data-notice.txt`. Duplication does not by
  itself make that text invalid. Preserve original notices; determine if a
  separate clarification is appropriate rather than silently altering an
  upstream notice. No notice named for Mapillary's historical BSD text appears
  in the inventory; determine whether it is present elsewhere and include it
  in a future candidate if applicable. The manifest alone inventories names and
  hashes, not all notice text. A historic `licenses.csv` is not a current
  dependency SBOM; assess each actual resolved package and how it is distributed
  rather than assuming each dependency's notice must be embedded in OpenSfM.
- **Grant conclusions:** the old OpenMVS README and historical Mapillary BSD
  license are meaningful affirmative evidence. Neither proves the grant for
  every later header change or every right in the assets. Header inclusion is
  evidence relevant to analysis, not by itself proof of what survives in the
  final ELF or of a legal conclusion. An unidentified model training corpus is
  not itself proof of infringement. The review's definitive grant and source
  claims should therefore be read as issues for qualified evaluation.

The report and the existing evidence agree that a final production candidate,
verified source/notice closure, qualified rights decisions and owner approvals
remain open. The reviewer identifies useful engineering work; none of this
reconciliation changes a gate or converts the discarded research build into a
release artifact.

## Prepared notice and corresponding-source plan

This is preparation for independent rights review and a later production
candidate. **It is not a complete notice set, source offer, permission to
redistribute, or a change to the research recipe or release gates.** The two
verbatim historical texts below have been prepared in the repository with
regression-tested SHA256s. They were **not** present as separately named
notices in the discarded pm1 payload, and are not wired into the checked-in
research or a production recipe. The separate disposable trial below added them.

| Prepared text | Source and SHA256 | Use and limitation |
| --- | --- | --- |
| [Mapillary OpenSfM BSD text](notices/mapillary-opensfm-2019-BSD-2-Clause.txt) | [Mapillary `d8cabec` LICENSE](https://github.com/mapillary/OpenSfM/blob/d8cabec9e8a510d0c1c3a5be97dd8f6657ef09f9/LICENSE), `541dafb605fb0f23df51c92cd6c8970a4d10d5e7bb7be9e6f91df798d997ec9e` | Historical evidence and a candidate notice for reviewed upstream contributions; applicability to every asset requires review. |
| [OpenSfM third-party OpenMVS README](notices/opensfm-openmvs-README.opensfm.txt) | [Pinned ODM fork README](https://github.com/OpenDroneMap/OpenSfM/blob/c5328439465e6ace011f39077d1077d7b1cdd65d/opensfm/src/third_party/openmvs/README.opensfm), `92939dfef2397588f3f7969b991b8b70a1d7eaaf43dac55d21a696d507bb0c39` | Preserve the original BSD assertion for the old header as evidence; this is **not a license text or resolution** for the newer header. |

### Private candidate with prepared notices

[Hosted research run 49130166081](https://github.com/Archont561/ODM-conda/actions/runs/49130166081)
built a distinct full-asset OpenCV 4.13 trial from repository revision
`d668b3b5b91b051c7657306ee23f60bcb1a4f944`, staging the existing research
recipe and builder without modifying the production recipe or release gates.
The candidate `opensfm-odm 0.5.2 research_notices_opencv413_873e7db_5`
has SHA256 `4bd4ee0e8a83bcd369638adaceee45e27cad74cde2c38a60708c2843fe3dccd4`.
Its package tests, separate fresh retest, existing bounded payload/RPATH audit
and exact checks for both added notice hashes passed. The 136 payload files
include the two notices under `share/licenses/opensfm-odm/`; the prior pm1
candidate had 134. Run metadata and declared runtime dependency specifications
are in [sanitized evidence](opensfm-notices-trial-evidence.json). Runtime
specifications are **not** a solved dependency inventory, and this count is not
a full content diff between candidates. The trial index contains 53 runtime
specifications but only 48 distinct names, including the `__glibc` virtual
package; these constraints are not 53 independently resolved packages.

The package and sources were discarded on the runner; the run retained zero
artifacts. This is **not a retained production candidate**, comprehensive
notice/source audit, legal clearance, full BoW/VLAD or ODM integration test,
or evidence of reproducibility. The two notices are conservative evidence,
not a finding of applicable grants. The research builder also copies the
fork's AGPL root LICENSE as `upstream-LICENSE.txt`; the trial's bounded audit
checks that the file exists but does not independently hash-check it as the
OpenMVS license. The older OpenMVS README's unqualified BSD label could be
misleading if presented without context. A future package must not present it as
an established grant for the newer header; qualified review must determine the
correct notices and an accurate accompanying explanation. Preparing a production
recipe, durable source handoff and a new exact release package remains open. After that trial,
the research audit was strengthened to verify the fork root license SHA256 for
both full and scoped OpenSfM; this new check was unit-tested, but it was not run
on the discarded candidate and does not establish OpenMVS-specific attribution.

The existing pm1 manifest lists the fork AGPL text, packaging MIT, sensor
readme, vmem GPL, psutil BSD, AKAZE, VLFeat and pybind11 notices. Review their
scope and required copyright/attribution, add any missing applicable texts to
the final package, and test exact installed and Conda metadata contents. The
manifest establishes file hashes, not full license coverage. Preserve upstream
notices verbatim; add clarifications separately where necessary. Do not rely on
`licenses.csv` as the final dependency inventory.

### Source material to identify and retain privately

1. The exact primary OpenSfM archive at `c5328439465e6ace011f39077d1077d7b1cdd65d`
   (SHA256 `2bd9ec9ed20c5b426ff2808734e0a8849e2375038e378105f97128e48d704f8e`),
   separately pinned pybind11 and vmem archives in the research recipe, all
   recipe patches and their source-revision correspondence. The Ceres-config
   patch changes OpenSfM CMake files, not Ceres itself.
2. Exact recipe, builder, fixtures, variants, configuration and scripts used to
   compile and install the candidate, plus modification notices where applicable.
   Include the selected full sensor and vocabulary assets in the scope of the
   rights and source review; do not assume they can be separately redistributed.
3. A record of the final **actual** build, host and run solve, with versions,
   builds, channels and verified source identities. Inventory dynamic libraries,
   linked static code and relevant headers. Evaluate obligations for each input
   and how it is distributed; not every dependency necessarily requires its
   notice or source inside the OpenSfM archive. The earlier fresh solve is not a
   lock or a complete source inventory for a future candidate.
4. A reviewed, durable source-availability method appropriate to the applicable
   grants, distribution channel and deployment. Verify the mechanism, access,
   content and retention before any binary release, and preserve source-before-
   binary ordering. A written offer is not universally the only mechanism;
   ephemeral CI artifacts and this metadata manifest are not the source handoff.

### Manual VM capture (private research only)

The VM is not assumed to be connected to this session. The following prepares a
**new** private research trial, not the discarded run above or a production
release. Replace `/path/to/private-disk` with an existing private directory.
Use a disk-backed directory with sufficient RAM/disk; do not upload
sources, databases, binaries, build prefixes or unreviewed logs. Keep existing
owner release gates closed. Commands assume a clean checkout of this branch and
Pixi; the VM operator must select or create a fresh runtime prefix containing
this exact local candidate before capture. Do not submit credentials or signed
URLs in reports.

```sh
pixi install --locked
WORK="$(mktemp -d /path/to/private-disk/opensfm-trial.XXXXXXXX)"
export WORK
PYTHONPATH=scripts pixi run python -c 'from pathlib import Path; import os; from prepare_opensfm_notices_trial import prepare_trial; prepare_trial(Path(os.environ["WORK"])/"stage")'
pixi run rattler-build build --recipe "$WORK/stage/research/recipes/opensfm-odm/recipe.yaml" \
  --target-platform linux-64 --variant-config recipes/variants.yaml \
  --channel conda-forge --channel-priority strict --keep-build \
  --output-dir "$WORK/output" --log-style plain
```

The preparation module is in `scripts`; use `PYTHONPATH=scripts` on the
preparation command when it is not already on the Python path. Identify the
single produced `.conda` file and run `pixi run rattler-build test
--package-file "$PACKAGE" --channel conda-forge --channel-priority strict`
and `pixi run python scripts/audit_open_research.py opensfm-odm "$PACKAGE"`.
The latter includes the payload checks and RPATH audit. Independently install
the exact package in a fresh runtime prefix and find the retained build and host
prefixes under the output build tree. Then use:

```sh
pixi run python scripts/opensfm_private_candidate_inventory.py \
  --package "$PACKAGE" --build "$BUILD_PREFIX" --host "$HOST_PREFIX" \
  --runtime "$RUNTIME_PREFIX" > "$WORK/candidate-metadata.json"
```

This tool snapshots and verifies candidate identity, bounded payload, SQLite
and two notice hashes; records only selected package identity, license metadata
and Conda metadata SHA256 values for the three supplied prefixes; and rejects
missing hashes. It requires distinct prefixes and runtime metadata matching the
candidate's version, build, platform and archive hash. Some Conda installations
may omit SHA256 metadata, including for a local package; such inputs are rejected
rather than silently accepted, and need independent investigation. The tool
has only synthetic unit tests, not a completed VM run.
It deliberately omits URLs and file lists. **Review the JSON before sharing**:
package names, versions, builds and license metadata still reveal environment
information. The supplied prefixes are caller assertions, not proven to be the
ones used to build/test the candidate; metadata hashes are not independent
verification of archive or installed bytes. The tool does not check RPATH,
source closure, license rights, relocation, full BoW/VLAD, ODM integration or
reproducibility. Capture the actual source references, binary archive hashes,
exact solver records and appropriately licensed integration evidence separately;
revalidate final production inputs and corresponding-source delivery once rights
and owner decisions are in place. A shared metadata record is not permission to
publish the underlying files.

No source archive, dataset or binary is being published by this plan. A qualified
reviewer and the owner must settle which grants and obligations apply, whether
these inputs can be distributed and which notices/source must accompany the
exact candidate. No affirmative grant or approval is inferred from preparation.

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

### Retained candidate: Seneca sparse reconstruction

Hosted run [49241352001](https://github.com/Archont561/ODM-conda/actions/runs/49241352001)
downloaded the research artifact from run 49145444267, installed it in a fresh
Pixi environment and checked the installed Conda record against the downloaded
package SHA256 `decbfa326b777d2f7ab84a49e5ba8b8a10e24526caaba004557a79077cbab28a`.
The pinned Seneca dataset commit was `9220acfdca75cc5e2dd6d27fe48550c5ae0877f2`;
the test used twelve images (IMG_0446 through IMG_0457), with two processes and
feature process size 1024. Metadata extraction, feature detection, matching,
track creation and sparse reconstruction passed. Three reconstructions contained
5,120 points in total; the largest had five shots. The test did not assert all
12 images registered, accuracy, full ODM integration, reproducibility, source
completeness or license clearance. No dataset or reconstruction was uploaded.
The temporary one-off cross-run test workflow was removed after execution because
its source artifact expires; the test helper remains available for adaptation.

### Registration coverage follow-up

Hosted [run 49241857592](https://github.com/Archont561/ODM-conda/actions/runs/49241857592)
reinstalled the **same** retained candidate (SHA256
`decbfa326b777d2f7ab84a49e5ba8b8a10e24526caaba004557a79077cbab28a`)
and ran the same twelve Seneca images twice. At `feature_process_size: 1024`,
11 distinct images registered across three disconnected reconstructions with
5, 3 and 3 shots and 5,336 points total. At size 2048, 11 registered across
components of the same sizes, with 4,747 points total. Both used two processes
and `matching_gps_neighbors: 0`. One image remained unregistered in each run;
the result does not establish whether it was the same image. Different point
counts in repeated runs do not by themselves diagnose a cause. These settings
and one small dataset do not establish accuracy, full ODM integration,
reproducibility or release readiness. No dataset or outputs were uploaded. The
one-off cross-run workflow was removed because its input artifact expires.

### Match-graph investigation

Run [49242533679](https://github.com/Archont561/ODM-conda/actions/runs/49242533679)
reinstalled the same exact artifact and inspected the pinned Seneca images with
`feature_process_size: 1024`, two processes and `matching_gps_neighbors: 0`.
The [metadata-only evidence](opensfm-registration-diagnostics-evidence.json)
records attempted pair counts, nonempty robust match records, detected features
and reconstruction membership; no image pixels, coordinates or output model
were uploaded.

- **12 images (0446–0457):** 51 of 66 possible pairs were attempted, 20 had
  nonempty saved matches. The nonempty match graph connected all 12 images,
  yet reconstruction remained split into 5-, 3- and 3-shot components. The
  unregistered image was `IMG_0455.jpg`; it had 4,940 detected features and
  two nonempty pair records. Four nonempty pair records joined images placed
  in different reconstruction components, including a record of 490 matches.
- **24 images (0446–0469):** 193 of 276 possible pairs were attempted, 63 had
  nonempty records and the match graph was connected. The largest reconstruction
  grew to 20 shots, plus a separate 3-shot component; `IMG_0455.jpg` remained
  unregistered despite 4,940 features and two nonempty pair records. Five
  nonempty records crossed the reconstructed component boundary.

These results show that fragmentation is **not explained solely by a disconnected
nonempty-match graph or absent detected features**. Nonempty pair records are
not proof that 3D geometry is suitable or that matches are correct; attempted
pair selection, camera geometry, track consistency and incremental registration
remain possible factors. `matching_gps_neighbors: 0` alone does not disable all
GPS-based pair filtering: the upstream default `matching_gps_distance` is 150.
The experiment did not establish why 0455 failed, why components split, spatial
accuracy or a package defect. Image selection and larger sample effects are not
isolated; no full ODM integration or release clearance is implied.

A follow-up [run 49243030433](https://github.com/Archont561/ODM-conda/actions/runs/49243030433)
explicitly set `matching_gps_distance: 0` as well as zero GPS neighbors. All
66/66 and 276/276 possible pairs were then attempted, versus 51 and 193 above.
The 12-image run again produced components with 5, 3 and 3 shots and left
0455 unregistered; the 24-image run again produced the *same membership* in
20- and 3-shot components and left 0455 unregistered. Nonempty pair counts
were 19 and 62, respectively. Thus, in these runs, relaxing this pair filter
alone did not resolve the fragmentation or register 0455. Matching and
reconstruction are not proven deterministic; differences in nonempty-pair
counts between runs cannot be attributed solely to this setting. Further
investigation should inspect track consistency, camera/EXIF and reconstruction
reports rather than treating pair counts as evidence of physical overlap.

### Track and resection follow-up

In [run 49244334988](https://github.com/Archont561/ODM-conda/actions/runs/49244334988),
the same artifact and 24-image all-pairs configuration produced two partial
reconstructions of 19 and 4 shots; `IMG_0455.jpg` again remained unregistered.
The [metadata-only evidence](opensfm-resection-diagnostics-evidence.json)
reports 72 track observations for that image, but only **1** track already had
a 3D point in the final 19-shot model and **4** in the final 4-shot model.
Post-hoc calls to the same resection function returned false for both. In this
pinned OpenSfM implementation, fewer than five 2D–3D correspondences causes an
early return; its configured acceptance threshold is ten inliers. Neither
post-hoc call reached the RANSAC inlier calculation.

All images were assigned the same camera ID; 0455 reported 4000×3000 pixels,
orientation 1 and focal ratio approximately 0.694. This rules out a *different
assigned camera ID* for that image in this run, not incorrect calibration,
EXIF, geometry or track quality. The reconstruction report lists two successful
bootstraps, neither using 0455, and marks 0455 unregistered. The grow report
omits failed resection attempts, so these **final-model** probes are not a
record of exactly what happened during incremental growth. Counts and component
membership also vary across runs (earlier 20+3 versus 19+4 here). These results
identify a concrete shortage of usable final-model correspondences, not why the
tracks failed to triangulate or whether this is a package defect. No dataset or
model was uploaded; accuracy, full ODM integration and legal gates remain open.

### Trace of the unregistered image's tracks

[Run 49244935509](https://github.com/Archont561/ODM-conda/actions/runs/49244935509)
repeated the 24-image all-pairs test with the same artifact and traced every
track observed by `IMG_0455.jpg`. This run had **65**, rather than the earlier
run's 72, target tracks; match and reconstruction results can vary. The
[metadata-only trace](opensfm-track-trace-evidence.json) found:

- The 65 tracks had observations in 0455 and only three other images: 0453
  (1 track), 0454 (26), and 0456 (44). These counts overlap because six tracks
  have three observations; the other 59 have two.
- None of the 65 tracks had an observation in the 19-shot final model. In the
  separate 4-shot model, 59 tracks had one registered view and six had two;
  all six two-view tracks were already represented by 3D points. Thus there
  were **no additional tracks with two registered views** in either model to
  probe for post-hoc triangulation. The probe did not triangulate any tracks.
- In a separate post-hoc resection probe against the 4-shot model, six 2D–3D
  correspondences produced five inliers, below the configured ten-inlier
  threshold. The 19-shot model had no correspondences. This is a final-model
  probe, not a recorded incremental failure or a validated threshold change.

In this run, sparse multi-view support for 0455 within each existing component
explains the observed final-model resection limitation more specifically than
an absence of detected features. It does **not** establish why pair matches or
tracks are sparse, why the two components split, whether the image physically
lacks overlap, or a package defect. No pixels, image coordinates, model or
source archive were uploaded. Full ODM integration, accuracy and rights remain
unverified.

### Image and feature-distribution inspection

The four pinned Seneca images 0453–0456 were downloaded locally and checked
against Git blob IDs `bcd84bd0ac6619ec233970ef8ee9a582febb6925`,
`96fbda8a086529db197528f28c7b7a2275adc3d4`,
`0ee5c1a0a44ceab5872620e14e05bd0703c58574`, and
`adebe1613692dfe693d1f89eb300fe0f927dfb1f`, respectively. A visual inspection
of downscaled images found that 0455 is dominated by a patterned field and
vegetated boundary, with substantial viewpoint/orientation differences among
these frames. This is qualitative: apparent texture and viewpoint do not prove
actual overlap, bad matches or the reason reconstruction failed. No image,
thumbnail or model was uploaded or committed.

On the same artifact, [run 49246172003](https://github.com/Archont561/ODM-conda/actions/runs/49246172003)
computed 3×3 image-grid aggregates for 0455 from the 24-image all-pairs test;
[metadata-only evidence](opensfm-feature-inspection-evidence.json) records
all grids. All 4,940 detected features populated every grid cell. However, 61
of 63 track observations fell in the bottom image third, and 57 of 63 in its
bottom-left cell. For the two nonempty saved pair-match records, 23/24 matches
with 0454 and 39/44 with 0456 lay in that same bottom-left cell. Match records
and tracks are different quantities and their counts must not be added as
independent observations. These are positions in the original EXIF-orientation-1
image, not measurements of geographic coverage or match correctness.

The concentration supports a hypothesis that the available matching support
for 0455 is spatially limited, despite features across the frame; it does not
show *why*, establish physical overlap or prove a package defect. The model
split 20+3 and 0455 again remained unregistered; configurations and results can
vary between runs. A geometric match visualization or independent overlap
assessment and a representative dataset are needed before changing thresholds
or drawing conclusions about accuracy and release readiness.

### Pair-geometry and local visualization follow-up

[Run 49829213693](https://github.com/Archont561/ODM-conda/actions/runs/49829213693)
retested the exact retained artifact with the same 24-image subset and computed
2D RANSAC summaries on its own saved matches. Coordinates were normalized to a
maximum image dimension of 1024 pixels; thresholds were 3 pixels for homography
and 1.5 pixels for the fundamental matrix. For 0455→0454, 27 of 29 saved
matches fit the estimated homography and their convex hull covered 2.256% of the
0455 image; 27 fit the estimated fundamental matrix. For 0455→0456, 49 of 50
fit the homography with a 6.594% target-image hull, and 49 fit the fundamental
matrix. These are fitted-consensus and footprint metrics, **not** independently
verified correct matches, 3D triangulability or spatial accuracy. Repetitive
patterns and planar geometry can produce misleading consensus.

Separately, a local diagnostic used OpenCV 4.10 SIFT (5,000 feature limit),
1024×768 resized copies, a 0.75 ratio test and 3-pixel homography RANSAC. It
found 6 inliers from 13 ratio-test matches for 0455→0454, and 50 from 55 for
0455→0456. A visual inspection of those *independent SIFT* overlays showed the
0455→0456 consensus concentrated in a narrow part of the patterned field; the
0455→0454 overlay had very few lines and some looked questionable. These are
not the artifact's HAHOG correspondences, and neither visualization nor a
RANSAC mask proves match correctness or physical overlap. No image, overlay,
model or coordinates were uploaded. Aggregate results and limitations are in
[metadata evidence](opensfm-pair-geometry-evidence.json).

The restricted support is consistent with the earlier track/resection findings,
but its ultimate cause and the effect on representative datasets remain
unresolved. Do not reduce match or resection thresholds based on this single
bounded test. This is not full ODM integration or release clearance.

### Independent COPR image-set test

[Run 49830936038](https://github.com/Archont561/ODM-conda/actions/runs/49830936038)
installed the exact retained candidate (SHA256
`decbfa326b777d2f7ab84a49e5ba8b8a10e24526caaba004557a79077cbab28a`) in a
fresh environment and processed all **41** images in the distinct pinned
[OpenDroneMap COPR dataset](https://github.com/OpenDroneMap/odm_data_copr),
commit `97cd18478ca1885f5713a11bf98d4bf96308b399`. The dataset credits Michele
M. Tobias and Alex Mandel and its repository declares CC BY-SA 4.0. No source
images or output models were uploaded. With two processes, feature process size
1024, and both GPS matching limits set to zero, metadata extraction, feature
detection, matching, track creation and sparse reconstruction passed. All 820
possible pairs were attempted; 267 had nonempty saved matches, and their match
graph included all 41 images. One reconstruction registered **39 of 41** images
and contained 37,852 points; two images remained unregistered. Metadata is in
[opensfm-copr-artifact-test-evidence.json](opensfm-copr-artifact-test-evidence.json).

This is a second dataset and better coverage than the small Seneca subsets, not
proof that it represents the owner's target dataset or that all images will
register. No ground control was used; accuracy, reproducibility, full ODM
integration, dependency/source closure and package rights remain unverified.

### ODM fast-orthophoto integration with the exact full artifact

[Run 49835922072](https://github.com/Archont561/ODM-conda/actions/runs/49835922072)
substituted the exact downloaded full OpenSfM candidate (SHA256
`decbfa326b777d2f7ab84a49e5ba8b8a10e24526caaba004557a79077cbab28a`)
for the scoped component in a private **fast-orthophoto** ODM research build.
The trial explicitly changed the temporary ODM recipe dependency and audited
the full package and prepared notices. It used the TetraFlow research variant,
reduced JPEG XL and reduced runtime profile; these are research choices, not
production selection. The private bundle helper required the fresh Pixi lock
to select exactly the local package set, including this candidate. It built the
component packages, retested the ODM package, replayed the locked solve in a
fresh relocated prefix, ran the ODM fast-orthophoto pipeline on all 41 pinned
COPR images, and required a nonempty orthophoto and report plus bounded GDAL
raster sanity checks. The job passed and uploaded **zero artifacts**; inputs,
bundle and outputs were discarded. Results are in
[metadata-only evidence](odm-full-opensfm-copr-integration-evidence.json).
COPR is credited to Michele M. Tobias and Alex Mandel; its repository declares
CC BY-SA 4.0.

The first trial [49832811134](https://github.com/Archont561/ODM-conda/actions/runs/49832811134)
failed because the trial adapter passed the full package to the **scoped**
identity audit. A sanitized log diagnosis identified this harness error; the
adapter was corrected to invoke the full audit, not to bypass it, and the
second trial passed. Neither run tested the full dense ODM pipeline, surveyed
ground-control accuracy, production packaging, dependency/source closure,
legal rights or reproducibility; no release gate was changed. The COPR input
is not demonstrated to represent the owner's target data.

### Private CPU dense ODM integration with the exact full artifact

[Run 49841394543](https://github.com/Archont561/ODM-conda/actions/runs/49841394543)
passed a private CPU dense research build and ODM package retest using the exact
retained full OpenSfM candidate (SHA256
`decbfa326b777d2f7ab84a49e5ba8b8a10e24526caaba004557a79077cbab28a`).
It verified installed package identities and replayed a locked 443-package solve
in a fresh relocated prefix without source or binary overlays. One pinned COPR
reconstruction used synthetic camera GPS, four controls, lowest point-cloud
quality and CPU dense OpenMVS; 3D model and report were skipped. The DSM passed
the harness checks, with four control locations covered by finite unmasked
values; the orthophoto passed bounded raster sanity and had four bands.
Metadata is in [dense evidence](odm-dense-full-opensfm-copr-evidence.json).
No binary, dataset or output artifact was uploaded by this trial.

This is a single research smoke test, not surveyed ground-control accuracy:
COPR's zero-valued Z lacks surveyed vertical provenance. It does not establish
full ODM functionality, repeatability, representative target data or hardware,
source or rights completeness, or release readiness. No release gate changed.

### Fresh candidate Boruszyn dense diagnostic

[Run 50265548259](https://github.com/Archont561/ODM-conda/actions/runs/50265548259)
built and audited a fresh full OpenSfM research candidate (SHA256
`681621f50d51b57b420748ffe2c1b7c0745362ae6535b7c72526dd5c0e3d5e07`),
not the expired previously retained artifact. The baseline and dense OpenMVS
packages were built and a locked prefix replayed in a fresh relocated location.
On pinned Boruszyn, ODM returned zero, produced a DSM file and a four-band
orthophoto that passed the bounded raster sanity check. The source GCP list
was unchanged, including a 0.5 m height inconsistency at one of six horizontal
locations. The DSM was checked for presence, not separately raster-validated.

**The overall job failed**, after the diagnostic reported success, with a
`FileNotFoundError` in the Boruszyn phase. Source inspection indicates the
adapter reused `project` for the ODM dataset and then tried to read its
`pixi.lock`; the hosted traceback was not independently inspected. This is a
likely reporting-harness error, not evidence that the pipeline failed, but the
job must not be reported as an end-to-end pass. See [metadata-only evidence]
(odm-boruszyn-fresh-trial-evidence.json). The trial used CPU lowest point-cloud
quality and skipped the 3D model and report. Ground-control survey precision
and vertical datum are unknown; no independent checkpoints or accuracy test
were used. No input, package or output artifacts were uploaded. No release,
rights, reproducibility or full ODM claim follows.

### Corrected Boruszyn dense diagnostic

[Run 50270827461](https://github.com/Archont561/ODM-conda/actions/runs/50270827461)
passed after separating the Pixi project and ODM input project paths. A fresh
full OpenSfM candidate was built and audited, then independently retested; its
SHA256 is `f7ec10a5d32b3c474a735aa587216c5b67013e82b066b65d7d343de6ac73ade6`.
The private component build, ODM package retest and 443-package relocated locked
replay passed. ODM returned zero for all 46 pinned Boruszyn images; a DSM file
was present and the four-band orthophoto passed bounded raster sanity. The six
control locations were unchanged, including one inconsistent height. Details
are in [metadata-only evidence](odm-boruszyn-corrected-trial-evidence.json).
The previous run remains an overall failure as documented above.

The DSM was checked for presence only, not content or accuracy. This single CPU
research smoke used lowest point-cloud quality and skipped 3D model and report.
No independent checkpoints, verified survey precision or vertical datum were
available. It does not establish surveyed accuracy, full ODM, repeatability,
rights or release readiness; no binary, dataset or output artifact was uploaded.

### Boruszyn DSM pixel inspection

[Run 50277246152](https://github.com/Archont561/ODM-conda/actions/runs/50277246152)
used a fresh full OpenSfM candidate, SHA256
`29568af0bc237ecb15fb80782efb8ed6ce6e0843eedb93bad1783c61b3b22989`,
not the candidate from the preceding run. The hosted job completed successfully
with the original structural and finite-pixel validator, but the DSM is
**constant**: 63 by 54 pixels, all 3,402 unmasked and finite, with zero
elevation range. This is not an informative reconstructed elevation surface.
The original validator checked finite data but did not reject constant rasters;
it has been tightened afterward with a regression test. A constant raster can
represent flat terrain in other contexts, but this diagnostic cannot establish
a meaningful surface from it. The cause remains unknown: no point cloud or
unreviewed logs were uploaded or inspected.

See [metadata-only evidence](odm-boruszyn-dsm-validation-evidence.json). The
unchanged source controls include one inconsistent height; ground survey
accuracy and vertical datum remain unknown. No independent checkpoint,
accuracy, full ODM, rights or release-readiness claim follows.

### Boruszyn point-cloud and DEM investigation

[Run 50314832106](https://github.com/Archont561/ODM-conda/actions/runs/50314832106)
used a new full OpenSfM candidate, SHA256
`10766716d9b556cc9586c4f4b0688c7b03fb64d69c974d351f01f53c73ddb8cb`.
One OpenSfM component contained 46 registered shots and 19,912 sparse points.
The OpenMVS dense PLY had only **142 points** and the filtered and georeferenced
clouds each had **141**. The georeferenced cloud's x/y/z spans were approximately
3.894, 3.495 and 2.695 coordinate units respectively; its CRS and units were
not independently verified. The unregistered OpenMVS PLY had z-span
about 4.169 in its own frame. These are bounds, not population distributions or
accuracy. For context, the input GCP x/y spans are approximately 180.930 and
296.420 m in EPSG:2180. These spans are not directly comparable without verifying
the cloud CRS, and controls need not bound expected dense coverage.

The DSM was 71×69, with GDAL-reported minimum and maximum both 0.684 and nodata
-9999. The constant is not the declared nodata value. The stricter validator
failed, so the job correctly **failed** rather than passing a constant DSM.
Elevation variation therefore existed in the small dense and georeferenced
clouds, but was absent in the generated raster's reported statistics. This
narrows the investigation to sampling, rasterization, or the sparsity and
coverage of the cloud, without proving the cause; the raster, point clouds and
raw logs were not uploaded. The full [sanitized evidence]
(odm-boruszyn-cloud-investigation-evidence.json) includes stage counts.

This single private lowest-quality CPU run kept all six input controls, including
the inconsistent height; survey precision and vertical datum are unverified.
It is not an accuracy, repeatability, representative-hardware, full ODM, rights,
or release-readiness validation.

### Boruszyn densification and DEM trace attempt

[Run 50324658420](https://github.com/Archont561/ODM-conda/actions/runs/50324658420)
built a fresh full OpenSfM research candidate (SHA256
`a43e5069841de780c140f1bbd69f57bc1b2a64293bc8604cb5f6f129611481d5`),
built dense components and replayed the locked relocated prefix. Its baseline
ODM execution failed before DEM generation: the last recognized stage was
`odm_filterpoints`, and the sanitized classifier found a no-points signature
somewhere in the full log. The flag does not independently prove the exact
exception or which operation produced the message. No raw log was uploaded.
The planned no-gapfill and low-quality comparisons **did not run**. This differs
from the earlier run that reached DEM with 141 filtered points; different
builds and runs prevent attributing the difference to a specific cause.
See [metadata evidence](odm-boruszyn-trace-evidence.json).

Inspection of the pinned ODM 3.6.2 source shows that lowest point-cloud quality
uses a 320-pixel depthmap minimum, and that DSM creation uses renderdem followed
by optional gap filling and median smoothing. These are code-path observations,
not measurements from the failed run or proof of the cause. The input still has
one inconsistent control height and unverified survey provenance; this is not
accuracy, full ODM, rights, reproducibility or release validation.

### Boruszyn stage-local trace and bounded comparisons

[Run 53041456591](https://github.com/Archont561/ODM-conda/actions/runs/53041456591)
passed using a newly built full OpenSfM candidate SHA256
`5a66e13fc32d4ef4857d99506c6e6bd0800332f480328b6267d9458358ff295e`.
Its baseline produced 158,364 OpenMVS points, 119,979 filtered points, and a
nonconstant DSM with 3,176 valid and 9,934 masked pixels, elevation range
approximately 1.348. With gap filling disabled, the same cloud yielded 452
valid and 12,658 masked pixels and range approximately 1.601. Low quality
reran from OpenMVS, producing 160,044 dense and 122,561 filtered points; the
DSM had 3,174 valid pixels and range approximately 1.123. Both lowest and low
settings reported a **320-pixel depthmap resolution**, so this is not a clean
comparison of different depthmap resolutions. Range and valid pixels are
descriptive, not accuracy or coverage validation.

All three DSM structural and finite-pixel checks passed; the new baseline did
not reproduce the earlier no-points filtering failure or constant DSM. Different
package builds and reconstructions prevent attributing these differences to a
specific cause. The two DEM cases reuse the baseline cloud, and the low-quality
case reruns downstream, not a fully independent experiment. Input controls remain
unchanged, including the known height inconsistency. Survey accuracy, vertical
datum, full ODM, repeatability, legal rights and release readiness remain open.
No imagery, clouds, rasters, packages or raw logs were uploaded.
[Metadata evidence](odm-boruszyn-stage-trace-evidence.json).

### Independent same-prefix Boruszyn repeats

[Run 53045257335](https://github.com/Archont561/ODM-conda/actions/runs/53045257335)
used two separate fresh project directories sequentially on the same runner,
with the same installed packages, pinned inputs and baseline CPU settings.
The fresh OpenSfM candidate SHA256 was
`1b6bb6d819fa5972b796a64689346bad3172e01c57854f770132bdb1414df774`;
the lock and all package identities were verified by replay. Both sparse
reconstructions had one component and 46 registered images, with 19,232 and
19,265 sparse points. OpenMVS outputs contained **154,245 versus 84 points**,
and filtering retained 104,277 versus 83. The divergence is already present
in the OpenMVS output before ODM filtering. Both logs reported 320-pixel
depthmaps and did not match either allowlisted OpenMVS fallback signature;
absence of those signatures does not rule out other failure mechanisms.

The first DSM had 3,789 valid pixels in a 139×138 raster; the second had only
24 in a 79×78 raster (~0.39%). Both passed the existing finite and nonconstant
pixel checks. **Those checks do not enforce meaningful coverage** and a passed
gate must not be interpreted as a usable surface. The DEM interpolation radii
also differed, so DSM comparisons alone cannot identify the cause. This is
strong evidence of variation in these two full reconstructions under a shared
prefix and settings, not proof of a specific component, nondeterminism source,
or equivalence of the sparse geometry.

The original controls, including one inconsistent height, were unchanged.
No independent surveyed accuracy, datum, full ODM, legal rights or release
readiness is established. No images, clouds, rasters, packages or raw logs were
uploaded. [Sanitized evidence](odm-boruszyn-repeat-evidence.json).

### Sparse-geometry and coverage investigation

[Run 53050230311](https://github.com/Archont561/ODM-conda/actions/runs/53050230311)
failed in its first trial, before any second-trial comparison. The sanitized
annotations report a `ScaffoldError` in `boruszyn_dense_pipeline`, without an
exact cause; no conclusion about the failure point beyond that phase is
justified. Fresh full OpenSfM candidate SHA256 was
`288b33bd8a2ca406eae57888939f1e68aefca81df0b7c281c1df8bfa0089f3d4`.
Before failing, the first case emitted aggregate metrics for one component,
46 shots, 19,835 sparse points, one camera model and 46 undistorted image files;
`scene.mvs` existed and was 1,066,514 bytes. The scene binary was not parsed;
its size does not establish input geometry, view count or content equality.
Sparse and undistorted reconstruction summary metrics are retained in
[the sanitized evidence](odm-boruszyn-geometry-evidence.json); axis ranges
are outlier-sensitive, units unverified, and they do not measure accuracy or
prove equivalence. This first case alone cannot explain earlier variability.

The DSM pixel validator now reports `valid_fraction_of_raster` explicitly.
This denominator is the rectangular raster, not the intended surveyed
footprint, and no dataset-independent coverage pass threshold has been
invented. Existing finite/nonconstant checks are not coverage or accuracy
certification. Controls were not altered, including the known height conflict.
No source images, clouds, rasters, package or raw logs were uploaded.

### Scoped phase reporting and geometry comparison

[Run 53053646910](https://github.com/Archont561/ODM-conda/actions/runs/53053646910)
completed both independent projects on one runner with the same installed
prefix, pinned input and baseline settings. Fresh candidate OpenSfM SHA256
`a199b3d0c93d146ea779dd68aa0de265d8c13eeee52da5dd8f11a422ea773a7c`.
Both sparse reconstructions had 46 shots and one component; they contained
19,284 versus 20,161 sparse points and undistorted image file counts were 46
in each. OpenMVS yielded only **27 versus 18 points**, respectively, both
retained after filtering; logged depthmap resolution was 320 pixels and no
allowlisted fallback marker matched. This successful run does not determine
the cause of the earlier failed geometry run or reproduce the previous contrast
between a large and tiny cloud.

Median nearest-camera distances were approximately 0.117 and 0.128; maxima
were 10.592 and 14.504. Point axis spans were approximately [17.07, 19.48,
133.26] versus [18.26, 118.80, 18.49], in unverified coordinate-system
units. These extrema are outlier-sensitive and axes differ; they do not prove
geometry equivalence, validity, or cause. OpenMVS scene files existed and
were 1,042,626 versus 1,074,930 bytes, but scene contents were not parsed.
See [aggregate evidence](odm-boruszyn-phase-evidence.json).

The first DSM had 3,264/3,264 valid pixels (100% of its rectangle), the
second 5/3,420 (~0.146%). Both passed the finite/nonconstant structural
validator. Full rectangle coverage is **not** proof of a valid surface,
particularly with only 27 source cloud points; nor does a small fraction
measure a surveyed footprint. Neither acceptance threshold nor surveyed
accuracy is established. The original controls retain the inconsistent
height; no data, images, cloud, raster, package or raw logs were uploaded.

### OpenMVS input and depth-map inspection

[Run 53057037358](https://github.com/Archont561/ODM-conda/actions/runs/53057037358)
failed on the second case at the DSM validator: it classified the surface as
constant, with min=max 1.612. Fresh full OpenSfM candidate SHA256
`5d6d3dc4d503239ca6b903364c6040d3cc6db72869cd1c6ce77c9e0f252da559`.
Both cases used independent project directories with the same installed prefix
and settings. Their OpenMVS input scenes were parsed privately using the
verified upstream parser from openMVS commit
`0aebb63a7dc72f2831615b441fdf2f474d7a0ea0` (archive SHA256
`4701b4490c8036bc548f23b949d871bd2c133386051aad051d1f3de912b26014`).
Both had 46 scene images and respectively 20,070 and 20,079 input vertices;
20,059 and 20,066 had two or more view records, with a median of three views
per vertex. These aggregate record counts do not establish geometric correctness.

Depthmaps at 320×240 were readable for 44 and 46 files respectively; they
contained 651,855/3,379,200 (19.29%) and 782,197/3,532,800 (22.14%) finite
positive depth pixels. Their OpenMVS PLY outputs had only 117 and 307 points.
These results locate a difference between retained positive depth samples and
final point count, but positive samples can be inconsistent, redundant,
filtered or otherwise unsuitable for fusion; this is not a fusion yield or a
confirmed root cause. The first DSM had 17 valid pixels out of 6,930; the
second failed the nonconstant check. No accuracy or release claim follows.

**Diagnostic correction:** the original workflow annotations for per-image
observation counts incorrectly matched external `Image.id` to vertex view
array indexes. Those fields are invalid and must be ignored. The reusable
helper is corrected; the discarded intermediate scene prevents reconstructing
the true per-image distributions for this run. Other reported counts do not
use that mapping. Input controls remain unchanged, including the height
inconsistency. No imagery, clouds, rasters, packages, source data or raw logs
were uploaded. [Aggregate evidence](odm-boruszyn-mvs-evidence.json).

### Instrumented OpenMVS dense-fusion trace

[Run 53130765711](https://github.com/Archont561/ODM-conda/actions/runs/53130765711)
used a disposable, privately instrumented OpenMVS build with counter-only
changes to the SHA256-verified pinned source. Full existing source, link-map,
package audit, recipe and retest checks remained in place. The instrumented
OpenMVS package SHA256 was
`334a7c7401415814d6cca7d707482b932672e8e18ef06417602f6c27cec877ea`;
the fresh OpenSfM SHA256 was
`00c9c4febd0a48a6949de0e0d7c9522985a743c0694f58de7e9cd0dcdbf4d3d9`.
This is not a release build, and instrumentation can affect timing.

The first reconstruction made 311,527 nonempty fusion candidates; 310,845
failed the configured minimum pixel support and 141,871 failed minimum view
support. Those categories overlap. Of the 682 meeting both gates, 336 failed
the conditional prior guard and 346 were kept at dense-fusion return. The
recursive probe counters included 865,810 depth mismatches, 3,943,563
nonpositive-depth probes, and other categories: these count *calls*, include
repeat visits and are not disjoint candidate fractions. The trace does not
show why the pixel or view support was low.

The later `scene_dense.ply` contained 15 points. No intermediate counter was
placed between fusion return and that file; source inspection identifies a
possible ROI crop, but whether it ran or caused the reduction was not observed.
ODM then failed at `odm_filterpoints` with a stage-local empty-cloud signature;
the filtered file existed and PDAL opened it but its summary was invalid, so
its exact count is not established. The pipeline stopped and repeat 2 was not
attempted. Neither the earlier failures nor the inconsistent GCP height are
resolved. This is not independent surveyed accuracy, reliability or release
validation. No source data, images, clouds, rasters, packages or raw logs were
uploaded. [Aggregate evidence](odm-boruszyn-fusion-evidence.json).

### Private OpenMVS ROI-crop trace

[Run 53143592662](https://github.com/Archont561/ODM-conda/actions/runs/53143592662)
completed two independent project directories under the same installed
instrumented prefix and baseline settings. Fresh OpenSfM candidate SHA256
`0e1ef3befb20e39175c9870a0fe96b15940ade04526a22bdab2c112a3c8c0d4c`;
instrumented OpenMVS SHA256
`933ec1a283c0c7ae89bce663e8e7b241474fa74d940fd82f2e7b28534f36d259`.
The private instrumentation only counts events; normal package and source
audits were retained. It is not a release build and can affect timing.

The crop was requested and applied in both runs. In the first, dense fusion
returned 433 points and ROI cropping left **240** (193 removed, ~44.6%).
The later `scene_dense.ply`, OpenMVS visibility-filtered PLY and ODM
filtered PLY each had 240 points. Its DSM passed finite/nonconstant checks
but had only 12 valid pixels out of 3,960 (~0.30% of the raster rectangle),
not meaningful coverage or independent accuracy validation.

In the second, fusion returned 110,611 and the ROI crop left **110,310**
(301 removed, ~0.27%). Both cases completed and passed the recorded
workflow checks, but the second case's final cloud and DSM detail annotation
was not returned; no exact post-crop filtering or DSM metrics for that case
are claimed. Crop removed different fractions in these runs. Since the earlier
346-to-15 case was a different reconstruction and its intermediates were
discarded, these results do not prove the earlier reduction's cause. They
also do not determine whether the crop is geographically correct or why
fusion output varies. Controls, including the known height inconsistency,
were unchanged. No imagery, cloud, raster, package, source data or raw log
was uploaded. [Aggregate evidence](odm-boruszyn-roi-evidence.json).

### ROI derivation and input geometry trace

Pinned OpenMVS source `0aebb63a7dc72f2831615b441fdf2f474d7a0ea0`
shows `DensifyPointCloud` attempts `EstimateROI` when the scene is not already
bounded and the configured ROI scale is positive. Estimation uses the sparse
cloud, camera poses and robust point weights; it chooses a fitted orientation
and checks weighted coverage before accepting a box. This describes the code
path, not the exact fit variant or correctness of any individual ROI.

[Run 53162252443](https://github.com/Archont561/ODM-conda/actions/runs/53162252443)
stopped in the first case at `odm_filterpoints`, with an empty-cloud
signature; repeat 2 was not run. The first DensifyPointCloud invocation
reported no initial bounding box, an ROI estimation attempt, and a bounded
scene afterwards. The resulting initial ROI contained 16,016 of 18,998
finite sparse points (~84.3%) and 40 of 46 valid camera centers. Its side
lengths in ROI-oriented axes were approximately [2.874, 2.204, 7.941];
the sparse-point extrema spans in the same axes were [35.182, 15.817,
119.418], and camera-center spans were [21.038, 9.619, 5.728]. Coordinates
were not exported. These are unverified scene units and extrema are highly
outlier-sensitive; a camera center outside a surface ROI is not in itself an
error. Box containment is not weighted coverage or surveyed accuracy.

Fusion kept 65 points; ROI cropping was requested and applied, leaving 16.
Both the first OpenMVS PLY and the later visibility-filtered PLY had 16
points; the ODM-filtered PLY was readable and empty. This directly observes
the 65→16→0 loss in this one new reconstruction, not the earlier run's
346→15 loss or a root cause for low fusion support. A second ROI-input
record came from a subsequent invocation on an already bounded scene and
should not be mistaken for an independent reconstruction.

The full OpenSfM candidate SHA256 was
`a458a7c4a64edd5dde761e6b0554a6b751e4f6ac1254fcc58d56f0cf86f94d97`;
the private instrumented OpenMVS package SHA256 was
`7cb47a6fae5c08d17633296ed9747a5b5c5e36dd0801b17624f9b8cc0fe4f761`.
Instrumented builds may affect timing and are not release candidates. The
known inconsistent GCP height remains unchanged. No imagery, source data,
clouds, rasters, packages or raw logs were uploaded. No independent accuracy,
rights or release validation is claimed.
[Sanitized metadata](odm-boruszyn-roi-input-evidence.json).

### Statistical filter replay

[Run 53165823685](https://github.com/Archont561/ODM-conda/actions/runs/53165823685)
completed two fresh Boruszyn reconstructions using the installed FPCFilter;
the counter instrument was a **separate replay**, not the filter invoked by
ODM. Both logged meanK 16, standard-deviation multiplier 5, concurrency 2,
and skipped FPCFilter crop and sampling. The 175-point input produced 174
points in ODM; replay counted 174 distances below threshold and one above.
The 109-point input produced 109 in ODM; replay counted all 109 below the
threshold. All neighbor searches returned the requested 17 points in both
replays. The installed and instrumented replay outputs were byte-identical in
these particular tests, and both installed-replay output counts matched ODM.
Instrumentation can alter timing and the upstream spacing estimate is
randomized; this does not prove deterministic or general equivalence.

As a separate controlled synthetic test with those settings, 16 input points
produced zero output in both installed and instrumented filters: all 16 queries
returned only 16 of 17 requested neighbors, all distances equaled the finite
threshold, and the strict less-than test retained none. A 17-point synthetic
fixture returned all 17 requested neighbors and retained all 17 points. These
fixtures demonstrate a concrete failure mode, not the cause of the earlier
16-point ODM failure: its original cloud and raw log were discarded and its
actual filter settings cannot be recovered. Upstream's handling of short
neighbor results warrants investigation before proposing a production fix.

Both new DSMs passed structural checks but had only 15/3,339 (~0.45%) and
29/3,162 (~0.92%) valid pixels in their raster rectangles; this is not
surveyed footprint coverage or independent accuracy. Known inconsistent GCP
heights remain unchanged. No imagery, cloud, raster, package, source data or
raw log was uploaded. These results do not establish repeatability, usability,
legal clearance or release readiness.
[Aggregate evidence](odm-boruszyn-fpc-evidence.json).

### Local small-cloud candidate experiment (not a package patch)

`fpcfilter_small_cloud_experiment.py` verifies the pinned filter header and
builds original and experimental executables from a separately verified source
copy, with synthetic data only. The baseline is unmodified pinned source, not
the installed package; the existing package patch affects radius sampling,
which was disabled in this experiment. The prototype caps each neighbor request at
the point count, returns without statistical filtering for fewer than two
points (reporting spacing zero), and accepts a distance exactly at a finite
threshold when the computed standard deviation is zero. The latter applies
to degenerate clouds of any size, not only small clouds. It does not change
any Conda recipe, distributed binary, owner gate or upstream source.

With meanK 16, standard-deviation multiplier 1 or 5, one or two threads,
and both no-normal ASCII and normal-bearing binary inputs, the original
rejected all of the 16-point fixture while the candidate retained 14 at
multiplier 1 and 16 at 5. Two-point and 24 coincident-point fixtures were
fully retained by the candidate but emptied by the original; a one-point
fixture was retained by the candidate. Empty inputs remained empty. On a
31-point clustered fixture with a distant point, both variants returned 30
matching records and removed that point in these tests; 17-point fixture
records also matched. On a separate 16-point clustered fixture, the candidate
removed the distant point at multiplier 1 but **retained it at multiplier 5**.
The current original emptied that fixture under both settings. Avoiding an
empty cloud is therefore not evidence that a result is clean or useful.

The experiment verifies output records and attributes on these fixtures; it
is not a real-data evaluation or proof of general correctness. In particular,
zero spacing for fewer than two points is a proposed sentinel whose downstream
semantics need review; nonfinite coordinates and the upstream shared RNG in
its parallel spacing estimate are not resolved. The original discarded 16-point
cloud cannot be replayed, and no conclusion is made about its precise cause.
Before considering a production patch, review intended statistical and spacing
semantics upstream, add broader real-cloud regression tests, and evaluate
concurrency and downstream behavior. Keep fusion/ROI investigations separate.
[Aggregate experiment results](fpcfilter-small-cloud-experiment.json).

### Review of the experimental candidate

Do not promote the prototype yet. At std 5, sample-standard-deviation
thresholding cannot reject any finite distance in a nondegenerate cloud of
26 or fewer points in exact arithmetic; preserving a cloud is not an outlier
quality guarantee. A one-point output would pass ODM's current nonempty check.
For the proposed zero-spacing sentinel, source inspection shows DEM radius
fallback and georeferenced LAS scale fallback, not proof of useful downstream
outputs. The two-point fixture reports spacing 0.5 for points one unit apart
because the existing sum is divided by the adjusted neighbor count. Returned
neighbor counts, nonfinite inputs and the pre-existing OpenMP RNG race remain
unresolved. Synthetic checks now reject matching empty ordinary outputs and
verify output-record multiplicities.
[Detailed findings and next tests](fpcfilter-small-cloud-review.md).

### Private real-cloud filter and downstream counterfactual

[Run 53173589301](https://github.com/Archont561/ODM-conda/actions/runs/53173589301)
completed a fresh reconstruction with unchanged controls and an installed
FPCFilter baseline. Its visibility-filtered cloud held 134,083 points and ODM
filtering retained 133,687; its DSM had 3,606/6,208 valid pixels (~58.1% of
its rectangle). Separate installed and candidate filter replays of the full
cloud both retained 133,687 points and had byte-identical PLY outputs in that
test. Their statistics were not covered by the PLY equality comparison.

Deterministic, evenly record-index-spaced subsets were taken from that same
cloud; they are not independent reconstructions or representative samples.
With the logged meanK 16, std 5 and concurrency 2, installed versus candidate
retention was 0 vs 1 for the one-point subset, 0 vs 2 for two points, and
0 vs 16 for 16 points. For the 17-, 26- and 27-point subsets, both retained
all points with byte-identical PLYs in each comparison. This real-derived
16-point input is not the earlier discarded 16-point cloud and does not
establish why that run failed.

For a counterfactual only, the 16-point subset was placed in the private
project and ODM was rerun from filterpoints through DEM with the experimental
binary overlaid in a disposable prefix; prior downstream outputs were removed.
It retained 16 points, georeferenced 16, and reported a finite, nonconstant
64×42 DSM with **2,688/2,688 valid pixels**. That structural pass and 100%
raster-rectangle fraction do not demonstrate surveyed footprint coverage,
independent accuracy, or a usable DSM from 16 points. The one-point subset was
only replayed through the filter, not downstream.

Spacing varied markedly across separate executions: for the same 16-point
subset the installed filter replay reported 0.83, the experimental replay
5.94, and the subsequent experimental ODM rerun 0.83. These are distinct
executions, not evidence identifying the cause: the spacing estimator samples
randomly and shares its RNG in a parallel loop, and reproducibility and thread
safety remain unresolved. Do not infer that candidate spacing is 5.94 or that
the apparent full raster is accurate. The installed FPCFilter package SHA256
was `ece134f7157877a1a720c3eb6e66ae0dde6e8b9f1b08e4f240d2506cda128c7c`;
full OpenSfM candidate SHA256 was
`7a94476c7341907faaa7eefc7ae2063b3eb069797a35154fbff176f6541bc479`.
No imagery, clouds, rasters, packages, source data or raw logs were uploaded.
No production gate or binary was changed; the
[interim research policy](fpcfilter-tiny-cloud-policy.md) retains the existing
empty-cloud failure and treats tiny-cloud outcomes as inconclusive.
[Aggregate evidence](odm-fpc-real-counterfactual-evidence.json).

### Spacing sampling and parallel investigation

Synthetic-only diagnostic runs separate three possible mechanisms. Random
sampling alone varied estimated spacing on the same 16-point mixed-density
fixture even at one thread (0.04 in 13/30, 1.34 in 17/30). With a fixed seed,
unsynchronized parallel RNG accesses yielded multiple sample-multiset
fingerprints in a 64-point test; source inspection identifies the shared mutable
engine, and a limited GCC ThreadSanitizer run reported RNG-stack races. The
sanitizer also emitted other warnings in OpenMP regions, so it is not an
exhaustive or clean concurrency assessment. Finally, with samples held fixed,
a two-mode fixture produced 0.0 in 26/30 and 1.34 in 4/30 four-thread runs
because the existing map has no specified tie-break; a diagnostic lowest-bin
rule was stable on that fixture only. Fixed seed and tie-break are experiments,
not approved production behavior. These observations do not prove the cause
of the earlier real-cloud variation or validate a DSM. No package was changed.
[Investigation](fpcfilter-spacing-rng-review.md) and
[aggregate evidence](fpcfilter-spacing-rng-evidence.json).

### Private real-cloud spacing evaluation: stopped on DSM failure

[Run 53179670446](https://github.com/Archont561/ODM-conda/actions/runs/53179670446)
failed at the **second** reconstruction's constant DSM (-0.051 throughout),
correctly rejected by the existing validator; no second-cloud spacing study
ran. Its generic phase label was stale from the first replay. The first cloud
had 347 input and 346 filtered points; its DSM had 26/2,809 valid pixels.
On one deterministic 64-point subset, 12 fixed-seed, serial-pre-sampled,
tie-break trials per thread count produced identical sample-sequence
fingerprints and spacing 0.04 for one, two and four threads. No modal ties
occurred in those fixed controls. Randomly seeded candidate and original
replays still varied; different draws prevent an accuracy or stability
comparison. Diagnostic PLYs matched for that subset.

GitHub truncated the aggregate annotation at 4,096 characters. Only the
complete 64-point results and full 347-point prefix summary are recovered;
remaining distributions and filter settings are unavailable. The full prefix
states all diagnostic PLYs matched, original-replay PLYs matched ODM, and
fixed-control fingerprints/spacing matched across threads. This is a single
reconstruction, not evidence of surveyed accuracy or approval of a particular
tie rule. Future aggregate notices are now split into bounded records. No
production binary or release gate changed.
[Details](fpcfilter-spacing-rng-review.md) and
[recovered evidence](odm-fpc-spacing-real-evidence.json).

### Private DSM intermediate trace attempt: failed, cause unconfirmed

[Run 53185045429](https://github.com/Archont561/ODM-conda/actions/runs/53185045429)
failed during `repeat_1_baseline_pipeline` with a generic `ScaffoldError`.
The exact reason and last ODM stage are unavailable: the private ODM log was
not uploaded and hosted log download failed. No baseline case or spacing
comparison annotation was returned, so do not infer that the prior constant
DSM was reproduced or that the second reconstruction ran.

Only four stage aggregates were returned. For an unlabelled DEM invocation,
three render tile groups contained 255, 463 and 814 valid pixels; the
67×53 tiles VRT had 814 valid pixels, while the 6×5 downsampled pre-fill
raster had 8. The reported merged VRT had 3,551/3,551 valid pixels and a
nonzero elevation range. These are intermediate raster-rectangle counts, not
coverage or accuracy. Crucially, the initial probe did **not** tag whether a
record was for the separate `mesh_dsm` used for 2.5D meshing or the final
`dsm`; the pinned source calls the same DEM routine for both. The records
therefore cannot identify where the previous final DSM became constant.
Smoothing and crop results were not recovered.

This step returned ten notices and two errors; issuing one notice per probe
exhausted the available per-step notice visibility. The helper now tags
`mesh_dsm`/`dsm`/`dtm` scopes and packs validated aggregates into bounded
notices, but a future workflow must budget **all** notices per step and
preserve an allowlisted failure reason. This corrects the earlier assumption
that splitting by size alone was sufficient. The failed run was not retried.
No production package or gate was changed, and no source data, images, clouds,
rasters, packages or raw logs were uploaded. No cause, accuracy or release
readiness is claimed.
[Recovered aggregates](odm-dem-trace-attempt-evidence.json).
