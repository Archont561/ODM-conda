# Review: experimental FPCFilter small-cloud handling

**Decision: do not promote the prototype to the Conda recipe.** It demonstrates
failure modes and possible mechanics, but its effect on data quality and
missing-spacing semantics needs a policy decision and real-data validation.
This is a source and synthetic-fixture review, not a completed ODM integration
run. The original failed 16-point cloud and raw log are unavailable.

Sources reviewed: the SHA-verified ODM archive
`5bdf8fe81b9ca47714e8a474139fd206b8090ac4315c2f530a58fcaef29cde5e`
(commit `47f41f1f2d09f7c15dff33dd3c15ab29c8a97d45`), and FPCFilter archive
`fb303e298ad5e5f246a20095ce0992b97e0cf6605387df5fd3e2d930516025a8`
(commit `6e0c1c0113939823b2ff3c2eef4d5907e7f5db6b`). The proposed code is in
`../scripts/fpcfilter_small_cloud_experiment.py`, not either source tree.

## Findings, highest impact first

1. **A successful result may merely bypass a failure, not remove outliers.**
   For a sample of *n* finite distances with sample standard deviation *s*,
   the largest possible standardized deviation `(distance - mean) / s` is at
   most `(n - 1) / sqrt(n)` for `s > 0`. At multiplier 5 this bound is less
   than 5 for `n <= 26`; in exact arithmetic every distance passes the strict
   `< mean + 5*s` comparison. The prototype also retains the exact zero-variance
   tie. Floating-point rounding and nonfinite values can complicate this bound
   in actual execution. Thus, after fixing short results, ODM's observed std 5
   cannot meaningfully reject a point by this rule in such tiny clouds. The
   synthetic 16-point distant-outlier fixture actually retained that outlier at
   std 5. Changing the multiplier or silently accepting these clouds would be a
   separate quality policy decision, not a mathematical fix.

2. **The one-point case changes ODM control flow.** The prototype preserves a
   lone point, whereas the original synthetic test discarded it. ODM's
   `stages/odm_filterpoints.py` checks only whether the filtered PLY has zero
   vertices; one point passes that particular check. Later stages may fail or
   generate meaningless products. Neither success nor failure downstream was
   tested for that case. Do not remove or weaken the existing empty-cloud check;
   decide explicitly whether very small clouds should fail, be preserved with a
   warning, or be subject to a separate quality check.

3. **Zero is not a neutral spacing value.** For fewer than two points the
   prototype writes `spacing: 0.0`. In pinned ODM, `opendm/point_cloud.py`
   `get_spacing` treats a nonpositive value as missing and falls back to
   `(resolution_fallback / 100) / 2`; `opendm/dem/commands.py` uses that for
   DEM and 2.5D mesh radius steps. In georeferenced LAS export,
   `stages/odm_georeferencing.py` calls `log10(0)`, catches the exception and
   retains the default 0.001 LAS scale. Its warning says it cannot find the
   stats file even if the file exists. These are source-level control-flow
   observations, not a downstream run or proof that those choices are suitable.
   Existing FPCFilter can also report zero for coincident points. The prototype
   makes a deliberate sentinel choice without an agreed contract.

4. **Two-point spacing changes the estimator, not just its safety.** The
   prototype limits the spacing search from three neighbors to two, and
   upstream divides the sum of non-self distances by the requested count. For
   synthetic points one unit apart, the candidate reported spacing 0.5, not 1.
   This preserves the code's existing divisor convention with a different
   count; whether that is the desired estimator and suitable for downstream
   radii must be reviewed. No physical units or dataset quality are implied.

5. **Capping requested count does not validate returned count.** For ordinary
   finite input with a correctly functioning index, no request exceeds the
   number of points; the prototype still ignores the count returned by
   nanoflann. Nonfinite coordinates, short results for other reasons, and
   invalid or nonfinite distances need explicit policy and tests. The shared
   random generator used by the parallel spacing estimation remains a data
   race; a multithreaded smoke test is not evidence of thread safety or
   repeatability. Those defects are outside this experiment's scope.

6. **Synthetic comparison is narrow.** The experiment uses separately
   compiled unmodified pinned source, not the installed package; the existing
   package patch concerns radius sampling, disabled in these tests. Only the
   filter header is verified by the experiment itself; source must first be
   extracted from an independently hash-verified archive. The test runner
   previously allowed an ordinary fixture to pass if *both* outputs were empty
   and checked output records by set membership, not multiplicity. Those
   weaknesses are now tightened; they did not change the reported observed
   results. The experiment does not establish compatibility for other PLY
   layouts, outliers, parameter ranges, clouds or downstream pipelines.

## Suggested validation before any package change

- Agree on a fail/warn/continue policy for very small clouds and zero-variance
  data; define an explicit missing-spacing contract with ODM consumers.
- Obtain upstream review of returned-neighbor handling and estimation semantics;
  address nonfinite inputs and the independent RNG race with focused tests.
- Exercise original and candidate on private real-cloud inputs, preserving
  crop/sampling/filter settings and checking downstream LAS, DEM, coverage,
  and failure behavior. Record aggregates only; do not infer surveyed accuracy.
- Keep source, licensing, owner approvals and release gates unchanged. A patch
  would require its own modified-source and package-build review.
