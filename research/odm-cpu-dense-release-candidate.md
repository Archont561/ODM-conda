# Proposed linux-64 CPU dense-orthophoto release candidate

This is an implementation plan, **not a production recipe, a release candidate,
or legal approval**. It proposes a first bounded deliverable: local single-scene
CPU dense reconstruction to an orthophoto and DSM, with 3D model and report
skipped. Support is limited to explicitly tested datasets, options and dependency
identities; no accuracy or datum claim is implied. Keep full ODM, GPU,
classification/DTM, split/merge, remote execution, EPT/COPC/3D tiles, video and
unvalidated image formats outside this first supported contract. A general ODM
installation would require separate expanded validation. The existing research
launcher rejects several unsupported modes but its denylist is not exhaustive and
is **not a security or complete support boundary**; invoking the app directly
bypasses it. A production interface needs a reviewed, fail-closed contract.

## Current reproducible starting point

The existing [`odm-dense-research` recipe](recipes/odm-dense-research/recipe.yaml)
pins ODM 3.6.2 source and five patches; it is explicitly `LicenseRef-Unreviewed`,
research-only and depends on research builds. It is **not publishable**. In
[run 43619978302](https://github.com/Archont561/ODM-conda/actions/runs/43619978302),
an earlier build 1 and a private 435-identity relocated lock replay completed a
35-image dense orthophoto with 3D skipped and no overlay. That is not build 6,
a retained final lock, a license review, or proof that every upstream option is
safe. Subsequent synthetic-GCP [run 46922312934](https://github.com/Archont561/ODM-conda/actions/runs/46922312934)
rebuilt build 6 and replayed 437 identities for four DSM reconstructions; its
images and elevations were synthetic and the complete third holdout result was
truncated. Neither run establishes independent geographic or vertical accuracy.
Dataset terms and rights remain separate from technical results.

Reproduce the **static direct-input inventory**, without downloading data or
building packages:

```sh
pixi run --frozen python scripts/odm_dense_release_inventory.py
```

It reads the current research recipe and registry. The output is not a solve or
a transitive bill of materials; registered-name gates do not transfer to
research/candidate variants. Do not treat a package name match as approval.

## Concrete release work

1. **Inputs and scope.** Choose a redistributable dataset and record rights,
   independent control/checkpoint provenance and expected output assertions.
   Define exact accepted CLI options, defaults and offline/network contract;
   use an allowlisted interface or equivalently complete validation. Do not
   infer AGL is an absolute datum. Avoid promising surveyed accuracy until an
   independent, datum-consistent test is available.
2. **Replace research identities.** The research recipe directly requires
   scoped OpenSfM, dense OpenMVS, OpenPointClass, five `odm-research-*` Python
   packages, and research variants of registered components. Review whether
   each is actually necessary in the bounded build before removing anything;
   ODM can import or invoke components even when a feature appears unused.
   Choose exact release identities and build genuine production recipes for
   missing dependencies. Registered `dem2mesh`, `poissonrecon-odm`, `renderdem`
   and `mvs-texturing-odm` currently have all four gates false. Published
   `fpcfilter`, `dem2points`, `fastrasterfilter` and `odm-orthophoto` gates
   cover their registered builds, not this recipe's research/candidate builds.
   The tested OpenCV 4.13 orthophoto candidate is distinct from published build 2.
3. **Rights and corresponding source.** Resolve OpenMVS archive restrictions,
   OpenSfM assets, MVE/texturing and Poisson dependencies, JXL/Cargo, and any
   model or dataset rights actually retained. Complete notices and source offers
   for exact binaries, including transitive components. Successful execution or
   removing an executable is not rights clearance for its source archive.
4. **Candidate solve and testing.** Build from pinned, reviewed sources into a
   private channel; retain an owner-controlled exact lock, package hashes,
   complete installed inventory and corresponding-source inventory. Test fresh
   and relocated installs, imports, executable and resource provenance, ABI and
   plugins, offline behavior, corrupt/failing inputs and output assertions.
   Run the bounded image-to-orthophoto/DSM path on the **same exact identities**.
   Replacement of any research binary with a published one is a new candidate
   requiring a fresh solve and validation, not a replay of earlier evidence.
5. **Publication gates.** Only after technical, source and legal work is complete,
   implement/register the real production ODM recipe and verify the release
   workflow can build its exact dependencies. The owner reviews all four gates
   for each exact candidate; publication and protected Prefix environment
   approval require separate authorization. The existing workflow publishes
   registered components individually, not the whole research bundle in one
   action. Never weaken these gates or overwrite a published binary identity.

An actual release lock and production recipe are deliberately not fabricated:
the exact package identities, lawful source paths, retained artifacts and
independent verification required for them have not yet been established.
