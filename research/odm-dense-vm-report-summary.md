# User-reported independent VM test of the dense research bundle

The user supplied an HTML execution report for the [VM guide](odm-dense-vm-testing.md),
pinned to guide commit `20544107e3b57c58662033b3cbe27eaa4e99c8a1`. These are
**user-reported observations**, not independently repeated by this repository's
CI, and this summary does not include the report's embedded images, raw logs,
credentials or dataset. The report identifies the research bundle artifact
`16634269447`, its independently checked ZIP SHA-256
`54395f795af8b083c89f1b4a912dc99b94e2dfc8baff8e2d4eb0b374cae61053`, and the
pinned replay helper commit `46f3438f8dc66b6225066c995dd8061c0798b965`.

It reports that a Linux x86-64 VM replayed **443 matching package identities**,
started the research launcher, and ran one COPR synthetic-GCP reconstruction:
1 attempted, 1 completed, 0 reported failures. The report records a readable
single-band DSM and a four-band orthophoto passing the guide's bounded metadata
and statistics checks. It reports 2 vCPUs and 1.9 GB RAM on that run; this is
one observation, **not a validated minimum requirement**.

The report also identifies a real guide gap: the optional reconstruction needed
`PROJ_DATA` (and the compatibility alias `PROJ_LIB`) configured before the
fixture starts. That guide is updated accordingly. It describes initial local
scratch-space exhaustion on a small `/tmp`; the guide now suggests disk-backed
`TMPDIR` and `PIXI_CACHE_DIR`. It also cautions against forwarding credentials
or signed download URLs to an unintended host; the guide continues to use GitHub
CLI or an authenticated browser rather than custom token-handling commands.

A pass is bounded to the checked research bundle and this one scene. It does not
establish independent surveyed elevations, absolute vertical accuracy, datum or
AGL correctness, visual quality, source completeness, license rights, full ODM
feature support, production readiness, or publication approval. User-reported
outputs are not uploaded or independently validated here. Independent source
and legal review, a durable final candidate and owner-controlled gates remain.
