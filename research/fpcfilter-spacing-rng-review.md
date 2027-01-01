# FPCFilter spacing sampling and concurrency investigation

## Scope and source behavior

This is a local synthetic-only investigation of pinned FPCFilter commit
`6e0c1c0113939823b2ff3c2eef4d5907e7f5db6b`, archive SHA256
`fb303e298ad5e5f246a20095ce0992b97e0cf6605387df5fd3e2d930516025a8`.
Diagnostic source edits add counters, a fixed seed, serial pre-sampling and/or
a test tie-break; they are **not** package changes. The experiment script
rechecks the filter header only; independently verify the complete archive
before use. The prior real 16-point cloud was discarded.

The pinned implementation draws `min(n, 10000)` point indices *with
replacement* using a random-device-seeded `std::mt19937_64`. It invokes the
same mutable generator inside an OpenMP loop without synchronization. Each
sample skips the first returned distance, sums the next two, divides by 3,
rounded upward to a 0.01 bin, and counted in a critical region. It then
iterates an `unordered_map` and chooses the first maximum-frequency bin, with
no explicit tie-break. These are modes of quantized per-sample distances, not
an actual median. Each sampling execution may differ; even serial execution
is not intended to give identical results.

## Controlled observations

Each configuration ran 30 times using GNU C++ 12.2, synthetic fixtures,
meanK 16 and std 5. A 16-point mixed-density fixture using the original random
seed path and **one thread** reported spacing 0.04 in 13 runs and 1.34 in 17.
Thus random sampling alone can change the estimator, independently of any
parallel RNG race. The short-neighbor issue in the unchanged filter means the
16-point outputs are empty; this experiment concerns spacing only.

With a fixed seed and the still-shared RNG, a 64-point fixture produced two
distinct sample-multiset fingerprints across 30 runs at both two and four
threads, versus one at one thread. Assignment of the same sequence to loop
iterations can differ even with serialized RNG, but different *multisets*
show more than that kind of permutation in these instrumented tests. Hashes
are 64-bit fingerprints, not a collision-proof equivalence check. The
underlying concurrent mutable RNG accesses have no synchronization in source.
ThreadSanitizer on an instrumented fixed-seed build reported RNG-stack data
races in the OpenMP loop; a serial-pre-sampling control had no RNG-stack race
report in one run. GCC ThreadSanitizer with libgomp also reported many other
warnings, including in critical regions, so OpenMP synchronization modeling is
limited and those reports must not be treated as an exhaustive race analysis
or proof that the control is clean.

In a deliberately constructed 16-point tie fixture, all 30 fixed-seed
serial-pre-sampled runs had identical sample-sequence fingerprints and two
modal bins. With the unchanged map tie handling and four threads, 26 runs
reported 0.0 and four reported 1.34, despite the same samples. A diagnostic
variant that chose the lowest tied bin reported 0.0 in all 30 runs. The
latter demonstrates one explicit tie policy, **not** that choosing the lowest
bin is correct for production. Timing and implementation-specific hash-map
iteration can affect which tied mode is selected.

These experiments identify multiple plausible mechanisms; they do not prove
which caused the real-cloud spacing values 0.83, 5.94 and 0.83. They also do
not establish that fixed seeds, a particular tie policy, or a new spacing
estimator would improve DSM accuracy. Full results and controls are in
[fpcfilter-spacing-rng-evidence.json](fpcfilter-spacing-rng-evidence.json).

## Recommended next work

- Design a thread-safe sampling strategy and explicit tie policy with upstream
  review; preserve statistical intent and avoid assuming fixed seeding is a
  product requirement. Include separate tests for random-seed variation,
  identical-sample tie behavior, and no concurrent RNG access.
- Test the implementation on more real clouds privately, including spacing,
  downstream radius and LAS behavior, and DSM coverage against a defined
  footprint; no surveyed accuracy claim without independent controls.
- Review small-cloud failure/spacing semantics separately. Do not weaken
  existing checks, change production packages, or infer release readiness from
  these diagnostic builds.

## Private real-cloud trial: partial result, stopped on failure

[Run 53179670446](https://github.com/Archont561/ODM-conda/actions/runs/53179670446)
was **not successful**. A first fresh Boruszyn reconstruction produced a
347-point filter input and 346 filtered/georeferenced points. Its 53×53 DSM
passed the finite/nonconstant validator but had only 26 valid pixels (~0.93%
of its rectangle). A deterministic 64-point record-index subset was replayed
12 times per configuration with one, two and four threads, comparing the
instrumented original with a randomly seeded, serial-pre-sampled variant
using the experimental lowest-bin tie rule, plus fixed-seed controls.

For that subset, all diagnostic PLY outputs were byte-identical and retained
64 points. The fixed-seed/serial-pre-sampled/tie-break control reported the
same sample-sequence **fingerprint** and spacing 0.04 across the tested thread
counts and runs; each fixed control had one modal bin, so these real-data
fixed controls did not exercise a tie. With random seeds, the pre-sampled
candidate still varied: its 12 one-thread trials reported values from 0.02 to
0.29. The original's 12 one-thread trials ranged from 0.02 to 0.34. These are
small, unpaired samples using different random draws, not evidence that one
variant is more accurate or statistically more stable; both can vary because
the test variant intentionally retains random seeding.

The complete 64-point object was recovered, as were the full 347-point case's
prefix fields: all diagnostic PLY outputs matched, the original-replay PLYs
matched ODM's PLY, and fixed-control sample-sequence fingerprints and spacing
matched across tested threads. GitHub truncated the aggregate annotation at
4,096 characters; remaining full-cloud variant distributions and recorded
settings are **unavailable**, not silently reconstructed. A 64-bit fingerprint
is not collision-proof. A helper now splits future aggregate annotations into
bounded records, but this trial was not rerun.

The second fresh reconstruction yielded 161 dense/filtered points and a
62×58 DSM with min=max -0.051. The existing constant-raster check failed;
the workflow stopped, and no second-cloud spacing comparison ran. Its generic
failure phase still named the prior first-case replay because the temporary
runner did not reset its phase before the second baseline; the explicit
second-case diagnostic identifies the DSM failure. This also means the study
does not establish the cause of that DSM failure. No images, source datasets,
clouds, rasters, packages, or raw logs were uploaded, and no production binary
or release gate changed. No surveyed accuracy or release claim is made.
[Recovered aggregate evidence](odm-fpc-spacing-real-evidence.json).

### Follow-up attempt did not reach a recoverable spacing comparison

The private DSM-intermediate run
[53185045429](https://github.com/Archont561/ODM-conda/actions/runs/53185045429)
failed in its first baseline with a generic `ScaffoldError`; exact cause and
last ODM stage are unavailable. It did not return spacing-comparison
annotations. Four intermediate raster notices were returned, but the probe
did not distinguish the 2.5D mesh DSM from the final DSM. Ten notices and two
errors surfaced in total; splitting records below 4,096 characters alone does
not overcome the per-step notice budget. The helper now tags scope and packs
records, but a future workflow must allocate all notices per step and expose
only allowlisted failure reasons. The failed workflow was not retried.
[Sanitized attempt evidence](odm-dem-trace-attempt-evidence.json).

### Isolated reporting trace (run 53189077433)

The redesigned reporting returned separately scoped DSM aggregates after a failure. The first ODM baseline exited successfully and passed structural DSM validation, but the study stopped with `trace_incomplete`: the final DSM `small_after_fill` record was not recovered. Its cause is unknown; the private log was discarded. The second baseline and spacing comparisons did not run. See `research/odm-dem-trace-v2-evidence.json`. The nonconstant DSM and rectangle pixel counts do not establish footprint coverage, accuracy, or repeatability.

### Trace framing investigation

A local reproduction using `GDALTermProgress` from the installed development GDAL library followed immediately by a Python trace print showed native progress output ending mid-line: the trace prefix followed `0...10...…90...` rather than starting a new line. The existing parser accepts records only at the beginning of a line, so it would drop such a record. The GDAL progress callback is used by the pinned ODM `gdal_fillnodata` code unless quiet mode is selected, and the missing record in run 53189077433 was emitted immediately after that call. The discarded private log prevents confirmation that this was the actual cause in that run.

The private trace runtime now inserts a newline before each aggregate record. A local reproduction using the same GDAL progress callback returned one correctly parsed trace, and a regression test exercises unterminated native output for both raster and tile traces. This change modifies diagnostic output framing only; it does not change ODM algorithms or suppress trace completeness checks. No hosted rerun was performed after the failed study.

### Hosted trace after framing fix (run 53192559656)

The reporting recovered `small_after_fill` for both mesh and final DSMs. The first baseline passed the structural DSM validator, with 111,308 filtered points. The second baseline had 386 filtered points; ODM exited zero, but the DSM validator rejected its constant output. In the second final DSM, the 5×6 downsampled raster contained one valid pixel before filling, and all 30 pixels were constant after filling. The 59×65 merged raster and pre-smoothing raster were nonconstant; the post-smoothing raster was constant at approximately −1.048 and remained constant after crop. Thus the transition observed in this run occurred across smoothing, after a fill based on one valid downsampled pixel; aggregates do not establish the complete mechanism or explain earlier reconstructions. The study stopped before spacing replay. See `research/odm-dem-trace-framing-retry-evidence.json`. Raster rectangle counts do not establish footprint coverage, surveyed accuracy, or repeatability.
