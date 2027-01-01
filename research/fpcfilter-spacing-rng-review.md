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
