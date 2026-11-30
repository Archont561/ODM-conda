# Surveyed near-zero imagery candidate: Madeira Beach

This is a feasibility investigation, **not an ODM ground-truth test**. No image,
survey data, or binary has been added to the repository or uploaded as an
artifact. A full pipeline on these images has not been run.

## Sources and reuse

Brown, Kranenburg and Morgan, USGS, *Time Series of Aerial Imagery from Small
Unmanned Aircraft Systems and Associated Ground Control Points: Madeira Beach,
Florida, July 2017 to June 2018*, [DOI 10.5066/P91TH157](https://doi.org/10.5066/P91TH157).
The [imagery metadata](https://cmgds.marine.usgs.gov/catalog/spcmsc/MadeiraBeachFL_UAS_Imagery_metadata.txt)
and [GCP metadata](https://cmgds.marine.usgs.gov/catalog/spcmsc/2017-2018_MadeiraBeachFL_GCPs_metadata.txt)
state that USGS-authored data are public domain and freely redistributable with
metadata and source attribution. This is source-specific evidence, not an owner
approval for a package or release.

## Observations

* The bounded GCP ZIP inspection in hosted runs 43721714189 and 43722350331
  found the 2017-08-16 survey has 52 points, nine within ±0.25 m NAVD88,
  including six marked check points. The closest absolute height is 0.021 m,
  and it is a check point. This is **near zero, not measured exact zero**.
  GCP archive SHA-256:
  `5a1517c4348a13db80722ca4781d2d8f3226c00970b344be91abdd96880e9a32`.
  July's GCP file is absent from that archive; use a matched survey date.
* GCP metadata states NAD83(2011) UTM zone 17N and NAVD88 orthometric
  elevations using GEOID12B, with 5 cm recommended vertical accuracy. This
  is a dataset-level statement, not a point-specific uncertainty estimate.
* The August imagery ZIP is 7,555,083,495 bytes and contains 466 JPEGs.
  Run 43722196942 read only bounded ZIP ranges and sampled ten images
  (164,870,650 bytes total); all had EXIF GPS and dimensions 4944×3280.
  Their camera positions were approximately 13.8–186.5 m from the nearest
  near-zero check point. This does **not** establish visibility, overlap,
  camera calibration or accurate pixel observations.
* The imagery metadata explicitly says camera vertical positions are **above
  ground level**, with ±5 m vertical uncertainty. Image positions may be off by
  as much as 20 m horizontally because of geotagging and clock precision. AGL
  EXIF heights cannot be treated as NAVD88 or ellipsoidal elevations; relying on
  them would invalidate an absolute-height comparison. Imagery metadata SHA-256
  in hosted run 43722350331:
  `b9b6f8f9e4a8f221c38a7920af81fe7f6a70a89717c096bd7aa62333171a1fd8`.
* The supplied GCP files contain geographic positions but not ODM image-pixel
  observations. The source's check-point designation alone does not establish
  independence in a new reconstruction. GCP coordinates and image positions
  need verified target identification in overlapping images, and checkpoints
  must be withheld from reconstruction and alignment. A surface sample must
  also represent the actual surveyed target rather than water, nodata or an
  unrelated DSM object.

## Next experiment and limitations

Identify several control targets in sufficient images spanning both submodels;
record reproducible image-pixel observations and uncertainty. Select separate
near-zero checkpoints that were never used for either model or its alignment.
Use a verified NAD83(2011)/NAVD88 GEOID12B transformation and make the
camera-height datum explicit; do not interpret AGL EXIF heights as absolute.
Verify independent submodel coverage and compare their unmodified DEMs and merged
output at the withheld target locations, recording errors and masks. A low
absolute height within survey uncertainty is not proof of an exact physical
zero, and forcing a zero would only be a controlled intervention.

The existing [real-derived trial](odm-real-data-zero-evidence.json) and
[SRTM-format overlap trial](odm-srtm-zero-overlap-evidence.json) test different
properties; neither supplies this independent validation. Their direct-app
split invocation bypasses restrictions in the private research launcher and is
not supported production behavior. Release, licensing, ABI and owner approval
gates remain unchanged.

## All-image proximity index and annotation preflight

Hosted run [46372890427](https://github.com/Archont561/ODM-conda/actions/runs/46372890427)
read bounded JPEG headers (122,209,292 range bytes) and found GPS in all
466 images. The six near-zero check points each had 16–23 camera centers
within 30 m and 49–73 within 60 m; each had four or five surveyed controls
within 100 m. These are horizontal distance counts, **not observed image
footprints**: geotag error, camera orientation, occlusion and target type can
make them misleading. No target has been identified, and no checkpoint has
been verified in two submodels. A transient ZIP-read failure occurred on an
initial attempt; the successful retry completed the index. No source data or
imagery were uploaded.

For manually established observations, `scripts/odm_checkpoint_preflight.py`
checks the internal consistency of a private JSON manifest and writes a new ODM
GCP file containing **only control points**. Its manifest has:

* `crs`: a simple horizontal EPSG CRS (e.g. `EPSG:6346` for the documented
  survey). It does not encode or validate a vertical datum. The pinned ODM
  version does not safely handle compound or geoid-qualified headers; the
  preflight rejects them. See the datum probe below before any experiment;
* `groups`: mapping of group names to arrays of image objects with `name`,
  `width`, and `height`; the same image can belong to both groups;
* `targets`: array of objects with unique `label`, `role` (`control` or
  `checkpoint`), finite surveyed `x`, `y`, `z`, and `observations` containing
  `{ "image": "...jpg", "px": 10, "py": 20 }` objects. Pixel coordinates
  are zero-based and must lie within the corresponding image dimensions.

Run `python scripts/odm_checkpoint_preflight.py private-manifest.json
private-gcp.txt`. It requires two or more groups, three controls and one
checkpoint per group, each observed in at least two group images. Those are
minimum consistency guards, not a guarantee of suitable geometry or accuracy.
It rejects repeated target labels/positions, invalid numbers, duplicate image
observations, and inconsistent image dimensions; it does not overwrite output.
The input manifest and generated file are private research inputs, not fixtures
or permission to upload survey data. Record observation uncertainty, target
identity, transform/grid provenance and hashes independently.

This preflight **does not** inspect images, check file hashes, validate the CRS,
correct AGL heights, execute ODM, guarantee image coverage, or prevent a separate
pipeline stage from using checkpoint coordinates. Verify actual configuration,
image groups, withheld coordinates and reconstruction outputs independently.
Shared images or controls also mean the submodels are not statistically
independent measurements. Source point labels remain unverified until visually
matched with the photographs.

## Private image shortlisting

`scripts/odm_checkpoint_shortlist.py` makes a local proximity report from the
**August 2017** survey text and extracted matching JPEGs. The parser was checked
against the published, SHA-256-verified GCP archive in hosted run
[46375488645](https://github.com/Archont561/ODM-conda/actions/runs/46375488645):
52 points and six near-zero checks; no survey data were uploaded. A synthetic
local integration also exercised EXIF extraction and GDAL transformation.

In the repository's restored `odm-dev` environment, use, for example:

```sh
pixi run -e odm-dev --frozen python scripts/odm_checkpoint_shortlist.py \
  /private/20170816_GCPs.txt /private/august-images CHECK_LABEL \
  /private/checkpoint-shortlist.json
```

Replace `CHECK_LABEL` with an actual survey **check point** label. The script
uses ExifTool and GDAL locally, with PROJ network access disabled. It transforms
camera longitude/latitude from WGS84 to NAD83(2011) UTM 17N (EPSG:6346)
for approximate horizontal ranking only; this transformation's accuracy has
not been validated for the survey. It does not use image altitudes or transform
survey elevations. The defaults shortlist camera centers within 60 m of each
point and controls within 100 m of the chosen check; change them with
`--radius` and `--control-radius`. The new JSON file is created exclusively
with mode 0600 and contains survey coordinates: keep it outside the repository
and do not upload it. The script assumes, but does not authenticate, the input
survey's origin, date or vertical datum.

Open candidate images locally and independently confirm target identity and
pixel positions. The shortlist is **not** proof that any point is visible,
that the images overlap, or that either submodel observes the checkpoint.
After manually assembling the two image groups and recording image-pixel
observations, run the earlier preflight; review actual ODM inputs to ensure the
checkpoint remains withheld. Camera AGL heights and GEOID12B handling remain
unresolved for the eventual absolute-elevation comparison.

## Offline pixel annotation

The repository includes an offline browser editor at
`research/checkpoint-annotator/index.html` and a starter-manifest builder. They
help record human observations; neither identifies targets automatically.
Keep the shortlist, group selection, JPEGs, manifest and GCP output in private
local storage, outside the repository.

1. Inspect the shortlist and manually choose candidate images for two submodels.
   Create a private JSON mapping group names to arrays of shortlisted image
   basenames, for example `{"first":["a.jpg","b.jpg"],"second":["b.jpg","c.jpg"]}`.
   This example is synthetic and says nothing about real overlap. Groups may
   share images, so they are not automatically independent reconstructions.
2. Build an **unannotated** starter, specifying the horizontal CRS only after
   reviewing the survey and ODM version. This does **not** resolve vertical
   datum or make the generated GCP file safe for an absolute-height test:

   ```sh
   pixi run --frozen python scripts/odm_checkpoint_manifest.py \
     /private/checkpoint-shortlist.json /private/groups.json \
     /private/starter.json --crs 'EPSG:6346'
   ```

   All nearby controls are included as candidates, not assumed visible; the
   selected survey checkpoint remains a checkpoint. The starter is created with
   mode 0600 and will fail preflight until sufficient observations are recorded.
3. Open `research/checkpoint-annotator/index.html` locally in a browser; load
   the starter JSON and selected matching JPEGs. Select a target and image,
   zoom, and click the visually identified target center. Export the edited
   manifest to private storage. Each target must be identified independently;
   GPS proximity alone cannot distinguish it from another feature. The editor
   reads files locally and its content-security policy denies network resources.
   It rejects JPEG EXIF orientation other than 1, malformed orientation, and
   image dimensions inconsistent with the manifest, to avoid recording pixels
   in a rotated display. If a private copy needs orientation normalization,
   reverify its dimensions, image identity, and all coordinates before use.
4. Run `odm_checkpoint_preflight.py` on the exported file and inspect the real
   ODM inputs and outputs. The preflight produces control observations only;
   it does not enforce the checkpoint holdout in any other processing stage.
   Record target identification, point/pixel uncertainty, actual image groups,
   image hashes, and datum transformation provenance separately.

The coordinate-mapping and EXIF orientation code is tested with synthetic
examples. Hosted run [46377605069](https://github.com/Archont561/ODM-conda/actions/runs/46377605069)
opened the page as a local file in headless Chrome, loaded a synthetic JPEG and
manifest, clicked a pixel and verified the exported observation. The browser
harness is `tests/odm_checkpoint_annotator_browser.cjs`; it needs an installed
Chrome, `playwright-core` 1.56.1, and a synthetic 80×60 JPEG, with paths set by
`CHROME_PATH` and `CHECKPOINT_SYNTHETIC_JPEG`. This is not a measurement of
operator click accuracy. No real Madeira targets have yet been annotated or
validated here.

## Pinned ODM vertical-datum probe: do not use compound GCP headers

The pinned ODM source at commit `47f41f1f2d09f7c15dff33dd3c15ab29c8a97d45`
was inspected and probed with a **synthetic** coordinate. This found a concrete
problem with the compound-header example previously suggested here:

* Its `parse_srs_header` rejects `EPSG:6346+5703(GEOID12B)`. The unqualified
  `EPSG:6346+5703` parses, but `proj_srs_convert` sees no single EPSG code and
  converts it to PROJ4, which in this probe reduces the compound definition to
  a horizontal UTM projection plus vertical units, without a geoid grid or
  NAVD88 datum identity. `create_utm_copy` subsequently transforms to a
  **horizontal** WGS84 UTM CRS. A syntactically accepted header therefore is
  not evidence of a vertical transformation. The preflight and starter now
  reject compound/geoid-qualified headers rather than imply they are safe.
* With pyproj 3.7.2/PROJ 9.5.1 and GDAL 3.12.2/PROJ 9.7.1, the simplified
  source-CRS conversion left a synthetic 0.021 m Z unchanged. A separately
  specified GEOID12B grid operation on the same synthetic point yielded
  -24.319631771 m ellipsoidal height and round-tripped within 0.000032 m.
  These are test calculations, **not** a measured ground point or an ODM
  reconstruction. The discrepancy demonstrates why an implicit/ballpark
  conversion cannot be treated as validated vertical georeferencing.
* The public-domain NOAA GEOID12B CONUS grid was obtained as PROJ-data Git blob
  `1ac5aa8d81ae9866187be575fb725422c2c998bf`, SHA-256
  `954b4959720955ba781a015b8001017ce0c3c0895953991fc731594d58db4af1`;
  see [PROJ-data grid description](https://github.com/OSGeo/PROJ-data/blob/cdab44864a36a9f3c3e90a36637c5d8a86e624c6/us_noaa/us_noaa_README.txt)
  and [EPSG operation 6326](https://epsg.io/6326). The grid itself is not
  committed. Evidence and exact software versions are in
  [odm-gcp-datum-probe-evidence.json](odm-gcp-datum-probe-evidence.json).

The reproducible `scripts/odm_gcp_datum_probe.py` requires the pinned ODM
source, the checksum-verified grid in a PROJ data directory, pyproj, and GDAL
and PROJ executables; it performs no downloads. It executes the actual ODM
parser and CRS-import selection using a stub OSR object and then exercises
GDAL/PROJ command-line transforms. It is **not** an installed-package or full
pipeline test. The simple EPSG preflight check is syntactic only: it does not
verify that the chosen code is horizontal or that height values are valid.
Do not feed NAVD88 heights as though they were ellipsoidal merely to make the
header pass. A validated, explicit height handling strategy, package-level
verification, and actual held-out imagery measurements are still required.

## Installed ODM GCP datum probe

Hosted run [46379580522](https://github.com/Archont561/ODM-conda/actions/runs/46379580522)
rebuilt the private CPU research stack and replayed **437 package identities**
in a relocated prefix, without source or binary overlays. Its installed ODM
`GCPFile.create_utm_copy` and CRS parser were exercised on a synthetic point,
not on survey images. The exact package/lock hashes and versions are recorded
in [odm-installed-gcp-datum-evidence.json](odm-installed-gcp-datum-evidence.json).
The public-domain geoid grid stayed in the ephemeral runner; no artifacts were
uploaded.

* The installed parser rejected `EPSG:6346+5703(GEOID12B)`. A bare
  `EPSG:6346+5703` GCP was converted to `WGS84 UTM 17N` with the synthetic
  0.021 m Z unchanged, and its intermediate PROJ4 representation lacked
  NAVD88 identity and a geoid grid. This confirms the source-level concern for
  this tested package and environment.
* An **explicit external GEOID12B calculation** changed the same synthetic
  NAD83(2011)/NAVD88 height from 0.021 m to -24.319631771 m in NAD83(2011)
  ellipsoidal height. When passed under a horizontal `EPSG:6346` header, the
  installed GCP UTM-copy preserved that numerical Z. This only demonstrates
  numeric preservation in that step, not that the resulting GCPs are valid
  for an ODM reconstruction or that their vertical datum is encoded.

In particular, NAD83(2011) ellipsoidal and WGS84 ellipsoidal heights must not be
assumed identical for centimetre-level comparison; camera EXIF elevations are
AGL; the actual reconstruction, output datum and independent checkpoints remain
untested. An explicit grid conversion alone is **not** approval to use these
inputs as absolute WGS84 ground truth. Verify the full datum chain, camera
handling and downstream outputs in an installed pipeline before such a claim.
The test invokes an installed module directly; it does not validate the
restricted launcher or any production release.
