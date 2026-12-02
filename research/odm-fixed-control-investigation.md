# Fixed-control ODM repeat and coverage investigation

This continues the [repeat and coverage investigation](odm-repeat-coverage-investigation.md).
It is **not** an independent surveyed-elevation, measured-zero, GEOID12B or
production-release test.

## Method

Hosted [run 46893039012](https://github.com/Archont561/ODM-conda/actions/runs/46893039012)
rebuilt the private CPU research stack and replayed 437 package identities in a
relocated prefix without source or binary overlays. The installed research
launcher ran four separate single-scene DSM reconstructions using 41 images from
the pinned [COPR dataset](https://github.com/OpenDroneMap/odm_data_copr/tree/97cd18478ca1885f5713a11bf98d4bf96308b399).
3D model and report were skipped. The source credits Michele M. Tobias and Alex
Mandel and claims CC BY-SA 4.0; rights authority has not been independently
approved for release.

Four controls were held fixed for all runs. Four other source targets were
withheld entirely from those GCP files: two previously designated edge targets
and two previously designated central targets. They are fixed labels, not a
randomized sample or a systematic geometric classification. Source GCP heights
are zero-valued, but vertical survey provenance, uncertainty and actual zero
are unverified. All cameras received synthetic co-located GPS and 60 m altitude
tags; the first modified image set was copied to the other runs and image SHA-256
hashes were checked for equality. GCP content was generated identically. The
fixture checked each installed UTM GCP file for the control labels and absence
of withheld labels, and checked `bundle_use_gcp`, `bundle_use_gps`, and
`use_altitude_tag` configuration. Project paths differ between runs.

Raster sampling distinguishes outside extent, masked, nonfinite and valid pixels.
Valid mask coverage is not proof the intended ground target is visible or
reconstructed. A bounded 40×40 baseline-extent grid was sampled using nearest
neighbor in all four rasters; only positions valid in all four were retained.
The three repeat-minus-baseline differences per common position were pooled;
they share a baseline and are correlated. No imagery, GCP dataset, generated
raster, model or binary was uploaded.

## Results and limitations

* **4/4 reconstructions completed**; no crash recurred. Both edge and both
  central withheld coordinates had valid DSM pixels in all four runs. This
  establishes mask coverage for these four locations in this fixture, not
  independent checkpoint elevation accuracy or why the earlier configuration
  missed its two points.
* **726 of 1,600** candidate grid locations were jointly valid in all four
  outputs. The pooled 2,178 repeat-minus-baseline differences had a median of
  **−0.014 m** and a maximum absolute difference of **5.532 m**. These sampled
  raster differences reflect all uncontrolled reconstruction, geometry, extent
  and sampling effects; they are not an accuracy statistic or evidence that the
  prior altitude experiment had a causal effect.
* The earlier repeat exited 139, but it did not recur here. The cause is still
  unknown; no original core dump or stack is available. The fixture can emit
  sanitized, whitelisted stage/signature diagnostics if a later execution fails,
  without uploading raw logs or coordinates. This successful run cannot validate
  that a crash will be adequately diagnosed in every failure mode.

Package and lock hashes, counts, reported masks and scope are retained in
[odm-fixed-control-evidence.json](odm-fixed-control-evidence.json). The source
and camera metadata are synthetic research inputs: they do not establish a
vertical datum chain or the accuracy of actual survey checkpoints.

## Next steps

Investigate large raster discrepancies with per-run alignment and pixel/mask
comparisons, and capture a non-sensitive native stack if exit 139 recurs. Then
use actual visually identified targets with independently surveyed elevations,
validated vertical transformations and documented AGL handling. Four repetitions
of one scene do not establish general repeatability.
