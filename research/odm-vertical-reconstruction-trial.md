# Synthetic ODM vertical reconstruction sensitivity trial

This is **not** a surveyed vertical accuracy, GEOID12B, or natural-zero test.
The task's independently surveyed Madeira Beach checkpoints were not tested.

## Method and provenance

Hosted [run 46394925655](https://github.com/Archont561/ODM-conda/actions/runs/46394925655)
rebuilt the private CPU research stack and replayed 437 package identities in a
relocated prefix without source or binary overlays. It used the **installed
research launcher** for three separately executed single-scene dense DSM runs; 3D model
and report were skipped. Package and lock hashes are recorded in
[the evidence JSON](odm-vertical-reconstruction-evidence.json). No research
images, datasets, generated rasters or binaries were uploaded.

The 41-image [COPR dataset](https://github.com/OpenDroneMap/odm_data_copr/tree/97cd18478ca1885f5713a11bf98d4bf96308b399)
credits Michele M. Tobias and Alex Mandel and claims CC BY-SA 4.0. Its rights
authority has not been independently reviewed for release. The source GCP file
has zero-valued Z entries; independent vertical measurements, datum, uncertainty
and proof of natural zero have **not** been established. Six GCP labels were
used as controls and two were withheld from the GCP files; the withheld
locations are not independently surveyed elevation checkpoints. Two other
sparsely observed source GCP labels were excluded entirely.

On private copies only, all cameras received artificial co-located horizontal
GPS positions derived from the control positions, and artificial altitude tags.
The three cases used: zero-valued control heights and camera tag 60 m; controls
shifted by +10 m with camera tag 60 m; and unchanged controls with camera tag
120 m. The injected camera values are a synthetic AGL-like scenario, not actual
camera telemetry. All image pairs were eligible for matching. The installed
OpenSfM configuration recorded `bundle_use_gcp: true`, `bundle_use_gps: false`,
and `use_altitude_tag: true`. The trial checked that withheld labels did not
appear in the installed UTM GCP copies. It sampled DSM masks and pixels at the
two withheld horizontal locations and at a 40×40 grid over the baseline extent,
using nearest-neighbor reads without interpolating missing data.

## Findings

* Of two withheld locations, the three DSMs individually covered **0, 1 and 0**;
  none was jointly covered. Thus there is **no withheld-location height
  comparison**, and the missing values must not be treated as zero.
* Of 1,600 grid candidates, 545 had valid samples in all three rasters. The
  +10 m control case had a median difference of **+8.543 m** and a maximum
  absolute error from a uniform +10 m shift of **12.380 m** on those samples.
  Changing the artificial camera tag from 60 to 120 m had a median DSM
  difference of **−1.254 m**, with a maximum absolute difference of **5.536 m**.
  These are bounded sampled raster differences, not accuracy metrics or proof
  of a causal effect of altitude: separate reconstructions, mask selection,
  differing extents, sampling and stochastic behavior may contribute.
* An attempted fourth, repeated baseline in
  [run 46399203752](https://github.com/Archont561/ODM-conda/actions/runs/46399203752)
  ended with exit status **139** in the repeat case. The cause was not
  established, and no repeatability result is available. Do not infer that the
  observed differences are reproducible or solely caused by the interventions.

Previous attempts exposed a baseline failure, a test-side YAML boolean parsing
error, and insufficient withheld coverage; those did not validate the pipeline.
The retained fixture reproduces the successful three-case reporting path and
explicitly reports missing masks rather than replacing them with zeros.

## Remaining work

Investigate the intermittent exit status and establish repeatability on a
well-covered dataset. Then use actual image observations and withheld,
independently surveyed elevations with a verified NAD83(2011)/NAVD88-to-output
vertical transformation and documented camera-height handling. This trial does
not resolve the Madeira Beach imagery access or checkpoint-identification
blocker, nor authorize production package release.
