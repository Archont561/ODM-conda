# Interim policy for tiny point clouds

This is a conservative **research interpretation**, not an owner-approved
production gate or a new claim that other clouds are usable.

- Keep the existing ODM empty-cloud failure. Do not substitute the experimental
  filter into distributed packages or silently treat its nonempty output as a
  successful reconstruction.
- For the observed meanK 16 and std 5 setting, identify `n < 17` as a short
  neighbor-request case, and flag `n <= 26` as a range where, in exact
  arithmetic, the finite sample-standard-deviation rule cannot reject an
  observation at multiplier 5. These are diagnostic thresholds derived from
  specific settings, **not** validated minimum data-quality or release limits.
- Treat clouds in these ranges as **inconclusive**, and do not use nonempty
  output alone to assert DSM quality, coverage, accuracy or release readiness.
  In the private counterfactual only, exercise downstream stages to observe
  behavior; that experiment does not grant permission to ship or relax checks.
- Spacing `0` means unavailable/degenerate for this experiment, not a measured
  inter-point distance. Report the fallback behavior and resulting raster
  metrics separately. The proposed sentinel has not been approved as an API.
- Do not automatically lower std, keep all points, fabricate spacing, or claim
  this determines the cause of the discarded original input. A production
  fail/warn/continue decision and any quality threshold need a separately
  reviewed contract and validation, including independent accuracy evidence.
