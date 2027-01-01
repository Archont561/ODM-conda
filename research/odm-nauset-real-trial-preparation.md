# Coast Guard Beach / Nauset: private-trial preparation

This is preparation, not a completed test. No imagery, checkpoints, footprint,
or other data from this survey were downloaded, uploaded or reconstructed. The
sandbox cannot directly access the source's ScienceBase host. Do not infer real
coverage, accuracy or release readiness from this document.

## Candidate inputs and known constraints

The [USGS 2016 release](https://doi.org/10.5066/F7CN721H) provides original
images, surveyed control locations, and 144 independent cross-shore transect
points. The source describes the imagery and transects as public domain with
USGS attribution and metadata retained. See the
[imagery metadata](https://cmgds.marine.usgs.gov/catalog/whcmsc/SB_data_release/DR_F7CN721H/CACO_UAS_Images.html),
[control metadata](https://cmgds.marine.usgs.gov/catalog/whcmsc/SB_data_release/DR_F7CN721H/CACO_UAS_GCPs.faq.html),
and [transect metadata](https://cmgds.marine.usgs.gov/catalog/whcmsc/SB_data_release/DR_F7CN721H/CACO_UAS_transect_points.faq.html).
The flight-1 RGB-2 archive is approximately 4.1–4.2 GB; the USGS subsequently
used 1,122 of its 1,246 images in a separate photogrammetric point cloud. This
is not a promise that the current runner can process the full flight within
available resources. Image names can repeat between flights and some other
images lack altitude; stage one explicitly identified flight without renaming
or mixing source identities without a recorded mapping.

Control metadata states NAD83(2011) UTM zone 19N and NAVD88 Geoid12A metres.
Several targets moved or were removed between flights. Check labels, actual
flight/time, target observations, and vertical transformation against the
original metadata before use. Pinned ODM's simple EPSG input does not by itself
encode or validate orthometric height handling. Do not silently interpret GPS
ellipsoidal height as NAVD88. The 144 transect points are coordinates for
independent topographic evaluation, not necessarily identifiable image markers.
They must remain outside all controls, optimization, alignment and tuning; a
checkpoint lying outside coverage or on water/vegetation is not a valid terrain
comparison. Use a separately specified, documented ROI rather than defining the
coverage denominator from the output's raster rectangle.

## Local control-only preparation

`scripts/odm_single_scene_preflight.py` accepts a **private local** JSON
manifest and creates a new ODM GCP file containing only control observations.
Its single-scene schema uses `horizontal_crs` (simple EPSG string),
`vertical_reference` (nonempty descriptive string), `coordinate_units`
(`metres`), `images` (objects with `name`, `width`, `height`) and `points`.
Each point has `label`, `role` (`control` or `checkpoint`), `x`, `y`, `z`;
controls additionally need at least two `observations` objects with `image`,
`px`, `py`. Checkpoint observations are optional and never written. At least
three controls and one checkpoint are required; labels and XY positions cannot
repeat. The CLI refuses to overwrite its output and prints aggregate counts.

```sh
pixi run --frozen python scripts/odm_single_scene_preflight.py \
  /private/nauset-manifest.json /private/nauset-controls.txt
```

It checks syntax and internal consistency only. The operator must establish
that source files and hashes are authentic, coordinate systems are projected
and correctly transformed, observations are real target centers, checkpoints
are independent in *every* stage, and any ROI is valid and independent. It
performs no CRS/datum transformation, archive inspection, rasterization,
footprint check, visibility verification, reconstruction or accuracy analysis.

## Next execution prerequisites

1. Stage the actual rights-reviewed image archive, published control and
   checkpoint tables and metadata privately. Hash and inspect them without
   committing or uploading source data.
2. Define a documented independent, registered ROI and a fixed holdout split;
   manually verify image observations and resolve NAVD88 handling. Do not reuse
   control points as checkpoints. Retain excluded or unavailable point counts.
3. Build and lock the full-asset research stack, then privately reconstruct and
   capture scoped pre-fill support and final validity on the same grid. Compare
   to the ROI and withheld survey points only after registration/datum checks.
   Preserve all package, source and license review gates.
