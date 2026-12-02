# ODM repeated-raster diagnostics

This continues the [fixed-control trial](odm-fixed-control-investigation.md).
The earlier 5.532 m maximum came from a different hosted run whose rasters were
not retained. This investigation cannot identify that specific pixel or prove its
cause. It is not a surveyed-elevation, measured-zero, GEOID12B or release test.

## Method

Hosted [run 46900636333](https://github.com/Archont561/ODM-conda/actions/runs/46900636333)
rebuilt the private CPU stack and replayed 437 package identities without binary
or source overlays. Four single-scene DSM reconstructions used the installed
research launcher, the same four controls and the same byte-verified synthetic
GPS/altitude image inputs as the fixed-control design; 3D and report were
skipped. See that earlier document for COPR provenance and rights limitations.
Source GCP heights are zero-valued but not independently established surveyed
heights, and co-located camera GPS and 60 m altitude tags are synthetic.

On a 40×40 grid across the baseline extent, the fixture compared nearest-neighbor
pixels valid in all four DSMs. For each repeat separately it recorded median,
95th percentile absolute difference, maximum absolute difference and number of
samples exceeding 1 m. It also counted those samples whose **baseline** 3×3
neighborhood touched a mask edge, and measured baseline 3×3 height range at each
repeat's maximum-difference sample. These are local raster diagnostics; neither
is a registration analysis or causal attribution. Per-run rasters may have
different grid origins and extents despite the same reported resolution. The
fixture did not retain or compare the earlier outlier's location.

The runner used `strace` for process-execution and SIGSEGV/SIGBUS/SIGABRT
signals, storing the raw trace privately and only exposing allowlisted process
names and signal counts on a failure. It did **not** capture a native call stack.
Tracing can affect execution timing, and its ability to diagnose every crash is
not established. No raw trace, image, survey data, raster, model or binary was
uploaded.

## Findings

* All four runs completed, so the earlier exit 139 **did not recur** and its
  cause remains unknown. No crash stack was produced.
* Of 1,600 candidate grid positions, 704 were valid in all four rasters.
  Repeat-minus-baseline median differences were **−0.097, −0.042, and −0.013 m**;
  absolute 95th percentiles were **0.879, 0.296, and 0.218 m**; maxima were
  **1.257, 0.829, and 2.250 m** respectively. These are sampled differences,
  not vertical errors against a survey. All raster pixel sizes were approximately
  0.2 m with no rotation; origins and exact registration were not validated.
* The respective counts of common samples exceeding 1 m were **19, 0, and 8**.
  None touched a mask boundary in the baseline 3×3 neighborhood. At each run's
  maximum-difference sample, baseline 3×3 ranges were **0.382, 0.119, and
  0.428 m**. This limited check does not rule out a repeat's mask edge, a wider
  boundary, surface steepness elsewhere, scene changes due to reconstruction,
  or horizontal misregistration.
* The two central withheld coordinates had valid pixels in all runs. One of the
  two edge coordinates was masked in one run; the other was valid in all four.
  Mask coverage alone does not establish visibility or target-height accuracy.

Exact numerical evidence, package and lock hashes, and limitations are in
[odm-raster-repeat-diagnostics-evidence.json](odm-raster-repeat-diagnostics-evidence.json).
A small number of correlated runs on one scene cannot establish a general
repeatability distribution.

## Next steps

Measure horizontal registration and compare individual maximum-difference
neighborhoods in each private raster, distinguishing resampling from 3D geometry.
If exit 139 recurs, capture an appropriately sanitized native stack separately;
signal counts alone are insufficient. Ultimately test visually identified,
independently surveyed checkpoints with a verified datum and camera-height chain.
