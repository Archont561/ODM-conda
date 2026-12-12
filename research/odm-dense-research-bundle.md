# Temporary CPU dense research bundle

[Hosted run 49013355604](https://github.com/Archont561/ODM-conda/actions/runs/49013355604)
rebuilt the non-publishable research package set, solved 443 Conda identities,
replayed the lock in a fresh relocated prefix without source or binary overlays,
and completed one synthetic-GCP dense DSM/orthophoto smoke. The four-band
orthophoto passed bounded GDAL metadata/statistics checks; four withheld
positions had valid DSM pixels. These are not independent surveyed elevations
or visual/geographic accuracy validation.

The job sealed the rebuilt local Conda channel and its manifest, lock and
sanitized installed inventory, then independently invoked the bundle replay
helper with a fresh prefix and cache **within the same runner job**. Both the
sealed manifest and replayed package identities matched. It uploaded the
explicitly authorized temporary **research binary and metadata bundle**, not
build source archives, images, dataset, raw traces or pipeline outputs.
The artifact is `odm-private-dense-research-bundle` on the run page, ID
`16634269447`, 12,834,316 bytes; GitHub reports expiration at
**2026-12-13 19:28:43 UTC**. GitHub archive SHA-256:
`54395f795af8b083c89f1b4a912dc99b94e2dfc8baff8e2d4eb0b374cae61053`.
This is a public-repository Actions artifact: do not assume it is confidential.
The owner should download into appropriate controlled storage before expiry and
remove the temporary GitHub artifact afterward. Artifact storage and rights
review are owner responsibilities, not release approval.

Separately recorded manifest SHA-256:
`b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44`.
Lock SHA-256:
`881e0e24c77e2860c630180cc3ae9ee38e7d89d079fdf74ebeffaf8725b15da8`.
The sandbox could not download the artifact from GitHub's redirected storage,
so the uploaded archive was not independently verified after transfer. An owner
should compare the archive SHA-256, extract it into a private directory, then
run from this repository with Pixi installed:

```sh
pixi run --frozen python scripts/private_odm_bundle.py replay \
  --bundle /absolute/path/to/extracted-bundle \
  --manifest-sha256 b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44
```

The extracted bundle contains its own `private-bundle.json` at its root. Replay
binds loopback port 48179 and requires access to conda-forge for external
packages: only the private-channel archives are bundled. The helper rejects its
fast-only `--dataset` mode for dense bundles; the successful hosted smoke used a
separate fixture. Offline replay, independent-machine replay, a complete source
bundle, licensing clearance, full ODM capability and release approval are not
established. [Evidence](odm-dense-research-bundle-evidence.json) includes exact
candidate identities and limitations.

For a complete walkthrough, including an optional independent reconstruction, see [testing on another VM](odm-dense-vm-testing.md).
