# Independent-footprint real-data trial: acquisition preflight

Status: **blocked before execution**. This records dataset discovery and access
checks, not a real-data provenance, coverage, or checkpoint test. No imagery,
coordinate table, polygon, or raster was downloaded or processed.

## Candidates

### EuroSDR Wards Hill

The [publisher's v2 record](https://zenodo.org/records/10059050) describes a
350 × 250 m survey site with independent checkpoints, test surfaces and
profiles. Its file list has a 30.2 kB control/checkpoint spreadsheet, a 33.2 GB
phase-1 archive and a 9.9 GB phase-2 archive. The
[benchmark paper](https://doi.org/10.5194/isprs-archives-XLVIII-1-W3-2023-107-2023)
describes eight controls and 51 checkpoint targets; the targets are raised
approximately 0.15–0.45 m above the ground. A DSM sampled at their XY may
therefore represent surrounding terrain rather than the surveyed target plane;
visibility and measurement method must be established independently. Five
secondary test areas are mentioned in the paper, but a machine-readable,
registered ROI suitable for this specific reconstruction has not been obtained
or verified.

The publisher describes the dataset as open access; the page material we could
retrieve did not establish the dataset-specific reuse licence. This is not an
owner legal approval. Large archives must be inspected for their file contents,
checksums, CRS, vertical datum, target image observations, and coverage boundary
before defining a trial. The source spreadsheet describes reference coordinates,
not a guarantee that a checkpoint is identifiable or withheld in a new run.

### Sherbrooke gravel mine

The [2019 data paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC6554229/)
describes 158 images, 109 surveyed control/check points, image-space
observations, and a 25-image region with terrestrial-laser-scanner reference.
The article states CC BY 4.0; the separate image archive and reference data
rights have not been independently verified. The paper links imagery to Google
Drive. We have not obtained the files, verified target and CRS metadata, or
identified an independently digitized machine-readable ROI. Control/checkpoint
roles must be frozen independently for a new reconstruction; survey points
used for adjustment cannot also be counted as withheld checkpoints.

## Access checks and next required inputs

From this sandbox, HEAD requests to the exact publisher's small EuroSDR
spreadsheet and the linked Sherbrooke Drive location both failed with
`SSL_ERROR_SYSCALL`; these hosts are outside the permitted outbound list. The
web page metadata was readable via the browser retrieval tool, but that is not
the dataset and cannot substitute for the binary input. No attempt was made to
bypass network restrictions. The previous Madeira Beach candidate has
public-domain source metadata, but its image observations and datum chain
remain unresolved; see `odm-surveyed-near-zero-candidate.md`.

To execute, stage a rights-cleared dataset and provide:

1. A pinned local imagery set and licences, plus an independently defined ROI
   polygon with explicit horizontal CRS, validity and rasterization convention.
2. Surveyed controls with verified image target observations, and separate
   withheld checkpoints with coordinates, target identity, horizontal CRS,
   vertical datum, units and uncertainty. Verify every withheld point was
   excluded from all fitting, alignment, selection and tuning steps.
3. A documented terrain/target interpretation and a validated datum transform.
   In particular, raised markers must not be silently evaluated as bare terrain.
4. Private-run permission and adequate resource budget. Keep imagery, source
   coordinates, raw logs and rasters private; report only reviewed aggregates.
   Do not invent an ROI, surveyed accuracy claim, or coverage threshold.

Run per-stage alignment checks and record original, interpolated and output
support separately within the independent ROI. Report excluded checkpoints
(outside ROI, nodata, obscured or datum-incompatible) rather than silently
removing them. A single scene does not establish general accuracy or a universal
threshold. Existing package, leak, legal, and release gates remain unchanged.
