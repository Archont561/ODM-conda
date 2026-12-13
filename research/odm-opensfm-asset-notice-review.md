# Scoped OpenSfM: retained sensor data and notice review

**Unresolved rights and attribution questions; not a legal decision.** The
pinned OpenSfM archive SHA256
`2bd9ec9ed20c5b426ff2808734e0a8849e2375038e378105f97128e48d704f8e`
was independently verified and five selected files inspected locally. Their
hashes, sizes and literal observations are in [metadata-only evidence](odm-opensfm-asset-notice-evidence.json).
The original source archive was not uploaded.

The scoped package audit of the [anchored research package](odm-opensfm-openmvs-source-review.md)
checked that `data/sensor_data.json` and `data/camera_calibration.yaml` were
present with the source hashes in this evidence; it excluded the two vocabulary
files and `sensor_data.sqlite`. This is a bounded asset hash check, not proof of
all installed files' origins or rights. The source `setup.py` lists the two
retained assets, and runtime `context.py` names them. Their exact values and
camera coverage were not evaluated here.

The archive's `sensor_data.readme.txt` attributes the database's first version
to Gregor Brdnik, creator of digicamdb.com, and claims the database is under
the same license as OpenSfM, described there as “Simplified BSD”. The archive's
root `LICENSE` contains the GNU Affero General Public License v3 text, while
`setup.py` declares `license="BSD"`. These are **different source statements**,
not a determination that all files use either license or that the statements
are legally incompatible. The readme also mentions calibration data but does
not by itself establish provenance or rights for every calibration entry.

For context only, GitHub's path history at the pinned commit lists the root
license change [“Our changes use AGPL”](https://github.com/OpenDroneMap/OpenSfM/commit/94fc8e5419218acdd0728c49e397cac2e58cd672)
in January 2021 and a later sensor readme/calibration change
[“feat: calibration database as YAML file”](https://github.com/OpenDroneMap/OpenSfM/commit/9268047c9763a58a4985b51a01b516c8823591db)
in March 2022. This history does not resolve the database grant, whether the
readme applies to every contribution, database rights or corresponding-source
obligations. It is not independent proof of authorship or permission. The
readme is source evidence, not an assertion that this notice is installed in
the exact binary package.

Reproduce the literal source checks with:

```sh
pixi run --frozen python scripts/odm_opensfm_asset_notice_review.py --opensfm /private/opensfm-pinned.tar.gz
```

The tool uses a hash-verified private snapshot. It does not verify historical
GitHub metadata, inspect every asset, evaluate grants, or approve a release.
The separately sourced pybind11, vmem, dependencies and excluded assets remain
outside this review.

## Recommended next work

- Have a qualified reviewer assess the initial database contribution, later
  changes and calibration data, their applicable grants and required notices.
- Verify the notice and corresponding source to be supplied for the exact final
  binary; neither package metadata nor upstream statements are a substitute.
- Continue OpenMVS/TetraFlow, other package and transitive source reviews, then
  test a final exact release solve. Keep owner gates unchanged.

A later [pinned Git tree scan](odm-opensfm-git-license-scan.md) independently
inventoried tracked text and notice filenames; binary data and separately pinned
submodule/dependency sources were outside its scan.
