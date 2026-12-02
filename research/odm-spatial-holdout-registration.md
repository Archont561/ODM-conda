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

The selection, guard-band assignment, fixed training bias, sampling and mask
handling are covered by synthetic unit tests. [Hosted run 46922312934](https://github.com/Archont561/ODM-conda/actions/runs/46922312934)
replayed 437 package identities without binary or source overlays and completed
four reconstructions. All four withheld positions had valid pixels in all four;
793 grid positions were jointly valid across the four runs.

The first two repeat pairs have complete held-out summaries. The training/test
counts were **278/238** and **271/232**. Training selected zero shift for both,
so their held-out selected and zero-shift results are identical: median absolute
residuals were **0.048 and 0.052 m**, 95th percentiles **0.190 and 0.278 m**,
and maxima **0.319 and 0.544 m**. Neither test set had a residual over 1 m.
These are differences between repeat reconstructions, not errors against surveyed
truth. Some larger four-way-grid differences were outside these test samples;
the holdout therefore does not establish that outliers are absent elsewhere.

The combined GitHub annotation was truncated at 4,096 characters, before the
third pair's summary. Downloading the raw hosted log failed, and private rasters
were not retained; the third result is **unknown**, not zero. Exact available
summaries and replay identities are in [the sanitized evidence](odm-spatial-holdout-registration-evidence.json).
The fixture now emits each sanitized pair as a separate `SAFE_REGISTRATION_PAIR`
line; any future hosted wrapper must explicitly forward those lines as individual
annotations. This mitigation has not yet been validated by another hosted run. The prior crash did not recur in these four runs;
no native stack was obtained.

Independent visually identified checkpoints and a verified datum and
camera-height chain remain necessary for vertical accuracy.
