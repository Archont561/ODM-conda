# Full-asset OpenSfM OpenCV 4.13: research trial

**Not publishable or a validation of all OpenSfM features.** [Run 49034240439](https://github.com/Archont561/ODM-conda/actions/runs/49034240439)
made a disposable research-only staging copy of the existing `opensfm-odm`
recipe, changed its OpenCV host/run ranges from 4.12 to 4.13, and assigned the
explicit private build identity `research_opencv413_873e7db_5`. The pinned
source, patch, separately pinned pybind11 and vmem, and the original research
builder were otherwise used. This experiment is distinct from the scoped build;
it does not modify a published package. No package, source or dataset was
uploaded or retained as a release artifact.

The package built, passed its research package tests and a separate fresh
retest, and passed the existing bounded payload and RPATH audit. Package SHA256
and identity are in [sanitized evidence](opensfm-full-opencv413-trial-evidence.json).
The build retained `sensor_data.sqlite`, SHA256
`45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31`,
and both pinned BoW/VLAD vocabularies. The new research fixture verifies the
SQLite digest and integrity, checks that OpenSfM returns one SQLite sensor
entry, loads both vocabulary arrays and performs one BoW nearest-neighbour
lookup. It does **not** run an image matching pipeline, full VLAD retrieval,
large reconstruction, or a final ODM stack. It is not evidence that all modes
work or that results are accurate. The source archive contains SQLite; unlike
the scoped candidate, this research builder copies the full runtime tree,
including SQLite, independently of upstream `setup.py`'s package-data list.

## What remains before publication

1. Review the upstream fork terms and the sensor JSON, calibration and SQLite
   database grants and attribution. The 2022 SQLite import contains many
   entries matching an AliceVision database that itself identifies multiple
   sources; see the [existing sensor investigation](open-components-license-review.md#sensor-database-composition-investigation).
   No source history alone establishes distribution rights.
2. Resolve the 10,000- and 64-word vocabularies' training-data provenance and
   redistribution terms. Upstream [PR 429](https://github.com/mapillary/OpenSfM/pull/429)
   and [PR 466](https://github.com/mapillary/OpenSfM/pull/466) describe BoW and
   trained VLAD usage but do not establish training-data rights. If rights cannot
   be established, evaluate independently sourced replacements or a scoped
   release; neither is implemented or approved by this trial.
3. Review vmem, pybind11, third parties, build/host/runtime dependencies,
   notices, source handoff and exact build inputs with a qualified reviewer.
   Finish controlled rebuild and investigation of native drift; this fresh
   build was not a controlled comparison with the prior scoped binaries.
4. Only after source, rights and scope decisions, create and register an actual
   production recipe with a new immutable identity; test the exact candidate
   in fresh and relocated prefixes, exercise supported BoW/VLAD and sensor
   modes on appropriately licensed datasets, and validate integration against
   the chosen ODM stack. Record reproducibility limits, source closure and
   owner decisions. Owner must separately approve the four component gates and
   publication. No gate or release was changed here.

A later [aggregate sensor source-label comparison](odm-sensor-source-overlap.md)
reproduces the SQLite/AliceVision overlap and records the historical file's
source labels; neither overlap nor those labels determine database rights.
