# ODM horizontal-shift and neighborhood investigation

This follows the [repeated-raster diagnostics](odm-raster-repeat-diagnostics.md).
[Hosted run 46911688823](https://github.com/Archont561/ODM-conda/actions/runs/46911688823)
rebuilt the private CPU research stack and replayed 437 package identities, with
no binary or source overlays. Four reconstructions used byte-identical synthetic
camera inputs, four fixed controls and four withheld coverage probes. COPR
control heights are zero-valued but not established surveyed elevations; camera
positions and heights are synthetic. This does not validate a datum, natural
zero or release readiness. The earlier 5.532 m outlier came from an unretained
raster in a different run and cannot be identified here.

## Method and results

All four reconstructions completed and all four withheld positions had valid
pixels in each. Across 802 jointly valid positions from a 40×40 grid, the three
repeat-minus-baseline maximum absolute differences were 2.320, 2.569 and
3.388 m. The three corresponding counts above 1 m were 26, 41 and 47; none had
a baseline 3×3 mask edge. These samples are not surveyed errors.

For each repeat separately, 25 nearest-neighbor horizontal shifts within ±2
pixels (0.2 m per pixel) were compared on **identical support across all
shifts** in that pair. The score was median absolute residual after subtracting
the median vertical difference. The 792, 765 and 768 common samples selected
shifts of (−1, −1), (1, 0) and (0, −1) pixels, respectively. Zero-shift scores
were 0.0605, 0.0460 and 0.0730 m; selected-shift scores were 0.0550, 0.0440 and
0.0590 m. Selection and evaluation use the same samples: these small score
improvements are exploratory, not independent proof of physical registration.
Indeed the centered 95th percentile worsened for the first two selected shifts;
the centered maximum worsened for all three. Pairwise support differs from the
four-way grid, so those results are not directly interchangeable.

At each pair's maximum zero-shift difference on that pair's support, bounded 7×7
baseline/repeat neighborhoods contained 49/48, 49/49 and 49/49 valid pixels;
height ranges were 0.281/0.933, 0.525/0.822 and 0.281/0.513 m. The single
missing repeat pixel in the first neighborhood does not establish the cause of
its difference. No coordinates or raster neighborhoods were exported, only
aggregate mask and range statistics. See the [exact sanitized evidence](odm-registration-diagnostics-evidence.json).

The prior exit 139 did not recur. Signal tracing was enabled, but is not a native
stack and does not explain that failure. This small, correlated, single-scene
experiment cannot characterize general repeatability or distinguish all
reconstruction, alignment and resampling effects.

## Next steps

Use held-out spatial samples or independent features to assess registration,
then compare robust interpolation and local 3D geometry in private; investigate
whether outliers persist across independently sampled locations. If the crash
recurs, capture a sanitized native stack. Obtain visually annotated independent
survey checkpoints and a verified datum and camera-height chain before claiming
vertical accuracy; AGL is not an absolute elevation.
