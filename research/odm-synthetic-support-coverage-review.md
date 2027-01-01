# Synthetic DEM support and coverage investigation

This research-only investigation uses an owner-created, synthetic plane, masks,
and rectangular region of interest (ROI). No real imagery, project raster, or
surveyed dataset was used. The earlier COPR and Boruszyn investigations have
source-attribution information, but the available aggregate reports do not
provide a registered independent footprint, aligned pre-fill support mask, or
independent reference elevations for this comparison. We therefore cannot use
those aggregate reports to calculate real footprint coverage or validate a
coverage threshold. See `odm-synthetic-support-coverage-evidence.json` for
results and limitations.

## Method

The 59×65 synthetic rasters use the three sparse layouts from
`odm-sparse-dem-synthetic-review.md`, now sampling an exact synthetic plane
`z = 10 + 0.02x + 0.03y`; units are arbitrary. A fixed 49×55 ROI has 2,695
pixels, defined independently of the final output raster. There are 46 valid
pre-fill pixels in each full raster, 27 within the isolated and two-anchor
ROIs, and 46 in the clustered ROI. Samples have no noise and come from the
reference plane itself. Near-zero observed-only error is consequently a
construction property, not an accuracy demonstration.

In this controlled grid, **pre-fill support** means the original finite raster
cell; **inferred** means a final valid cell at a location not valid in that
pre-fill raster. This deliberately conservative label does not mean every
inferred value is erroneous or lacks indirect neighbouring support. Pre-fill
DSM raster cells are themselves estimates, not independently surveyed values.
Four candidates use identical synthetic inputs: observed only; filled but not
smoothed; filled and radius-4 median smoothed; and the same smoothed result
masked back to the original support. The fill and filter are the same local
surrogates described in `odm-sparse-dem-synthetic-review.md`; results do not
validate an installed ODM pipeline or a published package.

## Findings

| Layout | Downsample support | Pre-fill support in ROI | Filled/smoothed valid in ROI | Valid output at unsupported locations |
|---|---:|---:|---:|---:|
| Isolated | 1/30 | 27/2,695 (1.00%) | 2,695/2,695 | 2,668/2,695 |
| Clustered | 1/30 | 46/2,695 (1.71%) | 2,695/2,695 | 2,649/2,695 |
| Two anchors | 2/30 | 27/2,695 (1.00%) | 2,695/2,695 | 2,668/2,695 |

A fully valid output ROI can therefore coexist with very little original
raster support. In the isolated fixture, filling without smoothing yields
synthetic-reference mean absolute error (MAE) ≈0.466 over all ROI pixels;
filled plus radius-4 smoothing gives ≈0.475. At the 27 supported cells, the
latter's MAE is ≈0.873, while observed-only is approximately zero by
construction. Masking the smoothed output to original support also leaves 27
pixels and retains that ≈0.873 error: a mask avoids presenting unsupported
locations as valid, but does **not** undo the smoothing-induced change. The
observed-only and filled alternatives cover different domains, so their MAEs
are not an equal-coverage ranking. Different layouts, noise, slopes, scenes,
resampling, and interpolation methods could change the outcome.

## Candidate safeguards and limits

1. **Report provenance, not just rectangle validity.** Record separately the
   ROI denominator, original valid support within it, post-fill/post-filter
   validity, and valid output without pre-fill support. Guard against empty,
   missing, nonfinite, misaligned, or invalid masks and report unavailable
   rather than assuming 100%. Use spatial distributions or grids and distances
   to support in addition to a single percentage. One valid downsample pixel
   is useful as a diagnostic, not a generally validated decision boundary.
2. **Define the denominator independently.** For real data, a permissioned,
   independently defined AOI/footprint with explicit CRS, datum, transforms,
   resolution, rasterization convention, exclusion masks and provenance is
   required. Reject misregistration or unknown denominator; do not infer
   surveyed-footprint coverage from the raster rectangle. Distinguish raw
   point support, rasterization, interpolation and extrapolation provenance.
3. **Treat alternatives as experiments.** An observed-only output and a
   provenance mask reduce apparent coverage; disabling smoothing may retain
   sparse peaks and noise. A mask applied after smoothing cannot recover lost
   elevations. Other neighbourhood, fill-distance, and support-aware filters
   require evaluation against independent checkpoints and common valid areas.
   None of these alternatives is approved as a production policy.
4. **Do not set a universal threshold from this fixture.** Calibrate against
   diverse permissioned real scenes, reference data, intended use, false
   acceptance/rejection costs, and observed failure modes. Keep the existing
   finite/nonconstant validation and release gates unchanged. Even a
   nonconstant or well-supported surface is not proof of spatial accuracy.

## Reproduction

Build the digest-verified local FastRasterFilter executable as described in
`odm-sparse-dem-synthetic-review.md`, then run:

```sh
python scripts/odm_synthetic_coverage_experiment.py \
  --gdal-library .pixi/envs/odm-dev/lib/libgdal.so \
  --gdal-bin .pixi/envs/odm-dev/bin \
  --filter .cache/dsm-synthetic/fastrasterfilter
```

Only generated synthetic rasters are used; temporary files are removed on exit.
The script reports metrics, not a pass/fail gate. Library differences can
change floating-point values.
