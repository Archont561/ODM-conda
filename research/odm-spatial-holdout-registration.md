# Spatially held-out repeat-registration diagnostic

This extends the [registration investigation](odm-registration-diagnostics.md).
It is a method for comparing repeated *synthetic* ODM rasters, not a surveyed
accuracy or absolute horizontal registration test.

## Design

A 40×40 grid is divided into alternating 10×10-index training and test blocks.
The outermost grid row and column of each block are excluded, providing a
one-grid-index guard on each side of a block boundary. A point is used only
when the baseline and all 25 candidate shifts of the repeat have valid finite
nearest-neighbor pixels there. Support is therefore identical across candidates
within each partition, though different raster pairs may have different support.
The ±2-pixel shift minimizing median absolute training residual after subtracting
the training median vertical bias is selected, with deterministic tie-breaking.
The training biases for the chosen and zero shifts are frozen; median, 95th
percentile, maximum absolute residual and counts over 1 m are then calculated
on held-out test blocks. The zero-shift comparator is evaluated on that same
test support. Empty train or test support is reported rather than interpreted.

The split is spatial rather than a random point split, but observations within
and across blocks can remain correlated, and the guard is in grid-index units,
not a validated physical independence distance. The DSMs are reconstructions of
the same scene, not independent surveyed references; shape differences, masks,
nearest-neighbor resampling and reconstruction variability can all affect the
scores. The selected shifts are not physical alignment proof. A single split
and few reconstructions cannot establish generalization across scenes. No raw
coordinates, imagery or raster values need leave the private runner.

## Validation status

The selection, guard-band assignment, fixed training bias and held-out scoring
are covered by synthetic unit tests. A hosted reconstruction is needed to obtain
real repeat-raster results for this method; do not infer such results from the
prior in-sample investigation. Independent visually identified checkpoints and
a verified datum and camera-height chain remain necessary for vertical accuracy.
