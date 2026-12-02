# ODM repeat and coverage investigation

This investigation follows the [three-case synthetic vertical trial](odm-vertical-reconstruction-trial.md).
It is not an independent survey, measured-zero validation, geoid test or release.

## Experiment

Hosted [run 46886141444](https://github.com/Archont561/ODM-conda/actions/runs/46886141444)
rebuilt the private CPU stack and replayed 437 package identities without overlays.
It ran two separate single-scene DSM reconstructions through the installed
research launcher using the same nominal controls, 41 COPR images, artificial
co-located camera positions and 60 m synthetic altitude. 3D model and report
were skipped. Their settings and intended controls were the same, but byte-level
identity of all generated image metadata was not checked.

The fixture changed which GCPs were withheld: two more centrally located labels
were withheld and six other labels served as controls. This is a **different
control geometry** from the earlier three-case trial, not a controlled diagnosis
of its missing coverage. These source zero-valued heights have no established
vertical measurement or uncertainty; withheld locations are not independent
surveyed elevation checkpoints. The retained fixture checks that withheld labels
are absent from each installed UTM GCP copy, and distinguishes raster exterior,
masked, nonfinite and valid samples.

## Results

* Both reconstructions completed, and each DSM had valid pixels at both withheld
  locations: **2/2 jointly covered**. Neither pixel proves that the actual target
  was reconstructed, that its height is accurate, or that selection will work
  for the earlier GCP geometry.
* Across a bounded 40×40 baseline-extent sample, 654 locations were valid in
  both rasters. The repeat-minus-baseline median was **−0.286 m**, and maximum
  absolute difference **7.037 m**. These are nearest-neighbor raster differences,
  not vertical accuracy; differing output extents, alignment, scene geometry,
  sampling and reconstruction variability can contribute. A single pair does
  not establish a distribution or general repeatability.
* The prior repeat attempt ended with status 139. This run did not reproduce the
  crash, so **its cause remains unknown**. It does not establish that the earlier
  changes in DSMs were caused by camera altitude or control Z rather than normal
  reconstruction variation. No core dump or stack trace was available from that
  expired ephemeral runner.

Exact hashes, scope and limits are recorded in
[odm-repeat-coverage-evidence.json](odm-repeat-coverage-evidence.json).
The data source claims CC BY-SA 4.0 and credits Michele M. Tobias and Alex
Mandel; its rights authority is not independently approved for release. No
research data, imagery, raster, model, or binary artifact was uploaded.

## Next steps

Run multiple identical-input repetitions with a controlled failure diagnostic
that preserves only non-sensitive stack/classification information, and test
center-versus-edge withheld targets without changing control geometry where
possible. Then use truly surveyed, visually identified checkpoints and a
validated vertical datum chain; this experiment does not resolve Madeira Beach
image access, camera AGL semantics, or full-pipeline datum validation.
