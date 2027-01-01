# Staged ODM CPU distribution: selected direction

The requested direction is a staged Linux-64 CPU distribution beginning with a
single-scene dense point cloud, DSM, and orthophoto workflow. Preserve the full
OpenSfM payload, including its camera database and both BoW/VLAD assets; do
not silently substitute the earlier reduced research payload. This selection is
not legal clearance, a release approval, or a declaration that any package is
production ready. The larger user goal remains a full ODM distribution; other
features need separate review and validation rather than being abandoned.

## First milestone boundary

- One Linux-64 scene, CPU only, local input and outputs: filtered point cloud,
  DSM and orthophoto. Controls may be supplied; checkpoints must be withheld
  and independently assessed. No surveyed accuracy, footprint coverage, or
  repeatability is promised.
- 3D textured model and report generation are not part of this first milestone;
  GPU, multi-node/split processing, remote execution, classification and DTM,
  EPT/COPC/3D tiles and other unvalidated paths are outside the contract.
  Dependency code may still be required by ODM, even when a feature is outside
  the supported interface; inspect imports and execution before removing it.
- Use the existing dense private integration as evidence only, not as a
  release candidate. Private reconstructions diverged and a constant DSM was
  caught by the strengthened validator. This unresolved reliability issue
  blocks claiming the workflow is generally usable or production ready.

## Immediate engineering step: scope adapter prototype

`scripts/odm_cpu_scope_prototype.py` is an **unpackaged research prototype**
that runs a caller-supplied existing `odm-dense-research` runner with a narrow
explicit argument list. It requests DSM, low feature quality and lowest dense
quality, skips 3D model/report, rejects unrecognized or abbreviated user flags,
and propagates the child exit status. It is runnable against an existing
research installation; tests use a harmless fake runner, not ODM. It does not
create a package, validate resulting rasters, verify rights, implement a secure
sandbox, or guarantee offline operation. Arbitrary supplied binaries and direct
ODM calls can bypass the adapter.

**Not a fail-closed production boundary:** pinned ODM loads settings from its
application `settings.yaml`, may resume or rerun previously generated project
state, and can have additional indirect options or environmental influences.
The adapter does not inspect or lock those sources or prevent the runner from
changing project files. Do not rely on it for isolation, trusted provenance,
production acceptance or any assertion that unsupported behavior is impossible.
A real product must define and test a complete effective-configuration contract,
prevent stale output reuse, validate outputs and handle permissions safely.

Example against a private installed runner (use a disposable project copy):

```sh
pixi run --frozen python scripts/odm_cpu_scope_prototype.py \
  --research-runner /absolute/private/prefix/bin/odm-dense-research \
  --project-path /absolute/private/projects \
  --gcp /absolute/private/controls.txt example
```

The project must already contain `example/images`. The sample paths are
illustrative, not bundled datasets or placeholders in a release recipe. Inputs
and outputs stay private; the adapter itself does not upload anything. Actual
ODM behavior, package hashes, resource use and accuracy are not tested by the
adapter's unit tests. Run the existing DSM validator separately; it checks
finite/nonconstant structure, not independent footprint coverage or accuracy.

## Release-critical work, still open

1. Resolve rights for the full OpenSfM assets and training provenance, ODM,
   OpenMVS archive, and all retained build/runtime source and notices. An owner
   or qualified reviewer must make the actual legal/source decisions. No release
   flags are changed by this scope decision.
2. Make a real production recipe and fail-closed effective interface only after
   the legal/source and dependency decisions, with complete immutable source
   staging and appropriately licensed assets. The research runner and its
   `LicenseRef-Unreviewed` recipe are not publishable.
3. Investigate and address sparse/dense reconstruction instability and DSM
   failure; define meaningful support and coverage validation using a
   permissioned real scene and independent registered ROI/checkpoints. Do not
   weaken existing sanity or leak checks. Bounds and thresholds require evidence,
   not just the synthetic study.
4. Build the exact final identities; retain the lock, binary hashes, inventory,
   source closure and required notices in owner-controlled storage. Test fresh
   and relocated environments, offline behavior, corrupt input, output validity,
   ABI and end-to-end processing with those exact artifacts and full assets.
5. Owner reviews the four per-component release gates and dispatches the
   appropriate build; publication and protected Prefix approval require separate
   authorization. This document does not grant either.

See `odm-cpu-dense-release-candidate.md`,
`odm-synthetic-support-coverage-review.md`, and
`odm-independent-footprint-preflight.md` for detailed evidence and blockers.
