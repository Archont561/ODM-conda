# Test the ODM CPU dense research bundle on another VM

This guide is for the temporary bundle from [run 49013355604](https://github.com/Archont561/ODM-conda/actions/runs/49013355604), artifact `odm-private-dense-research-bundle` (ID `16634269447`). GitHub reports it expires **2026-12-13 19:28:43 UTC**; if expired or deleted, it cannot be recovered with these commands. This is a **research-only** CPU build, not a production ODM package, release approval, corresponding-source bundle or independent accuracy validation.

The bundle is an artifact of a public repository. Do not assume it is confidential. Store it in a directory accessible only to the VM user, do not redistribute it, and delete the temporary GitHub artifact after the owner has retrieved and verified it. No secrets or user data should be posted in GitHub Actions logs, issues or PRs.

## 1. VM prerequisites

- Linux x86-64 (`linux-64`), with adequate disk and memory for Conda environments and, for the optional reconstruction, image processing. The exact minimum resources and other architectures have not been validated; a VM with 16 GB RAM and 30 GB free disk is a practical starting point, not a guaranteed minimum.
- Git, GitHub CLI (`gh`), Python 3, `unzip`, `curl`, and standard shell tools including `sha256sum`. Install Pixi **0.82.0**, for example using your organization's approved installation method. `./restore.sh` is another repo-supported option if the VM can access its sandbox transport, but it restores a much larger environment. The examples below assume `pixi`, `gh`, `git`, `python3`, `unzip`, and `curl` are on `PATH`.
- Access to `github.com`, `api.github.com`, GitHub's redirected Actions artifact storage, and the Conda channels in the bundle lock (notably conda-forge). GitHub Releases access alone is **not** sufficient: this is an Actions artifact, not a Release asset. The bundle does not include every external dependency; replay is not offline.
- Permission to download the artifact. Authenticate GitHub CLI on the VM using the VM's normal approved login process; don't paste a token into a command or chat. Check with `gh auth status`.
- Loopback port `127.0.0.1:48179` free. Do not expose the private Conda channel on a public interface. Avoid concurrent replay jobs on that port.

Check the host and create a private working directory **outside the Git checkout**:

```bash
set -euo pipefail
uname -s && uname -m
pixi --version
gh auth status
umask 077
WORK="$HOME/odm-dense-vm-test"
mkdir -p "$WORK"
chmod 700 "$WORK"
mkdir -p "$WORK/tmp" "$WORK/pixi-cache"
export TMPDIR="$WORK/tmp" PIXI_CACHE_DIR="$WORK/pixi-cache"
```

Use disk-backed storage for these directories, not a small tmpfs. Replay creates
fresh prefixes and a rattler cache under `$TMPDIR`; a small `/tmp` can run out
of space even when the home filesystem has sufficient free disk.

Continue only on Linux x86-64 and with Pixi 0.82.0. Use a fresh `$WORK`; the later extraction step refuses to overwrite an existing bundle directory.

## 2. Download and verify the artifact

Download the ZIP through GitHub CLI. The API redirects to GitHub's storage host, which must also be reachable. Alternatively, download the named artifact from the run page in an authenticated browser and place its unmodified ZIP at `$WORK/odm-dense-bundle.zip`.

```bash
gh api repos/Archont561/ODM-conda/actions/artifacts/16634269447/zip > "$WORK/odm-dense-bundle.zip"
printf '%s  %s\n' \
  '54395f795af8b083c89f1b4a912dc99b94e2dfc8baff8e2d4eb0b374cae61053' \
  "$WORK/odm-dense-bundle.zip" | sha256sum --check
```

The expected output is `OK`. **Stop if the download or hash check fails**; do not extract or run it. The hash is GitHub's reported SHA-256 for the artifact ZIP, recorded separately from its contents. The agent's sandbox could not download the redirected ZIP, so this verification has not yet been performed there. A 404 can indicate expiry, deletion, or insufficient permissions; a redirect/TLS failure can indicate that artifact storage is blocked. Use `gh` or the authenticated browser for the download; never forward an authorization header or token to the redirected storage host, and never share a signed download URL.

After the hash matches, extract into a new private directory:

```bash
BUNDLE="$WORK/bundle"
if [ -e "$BUNDLE" ]; then echo "Bundle directory already exists; choose a fresh WORK" >&2; exit 1; fi
mkdir -m 700 "$BUNDLE"
unzip -q "$WORK/odm-dense-bundle.zip" -d "$BUNDLE"
test -f "$BUNDLE/private-bundle.json" || { echo "Expected manifest missing from bundle root" >&2; exit 1; }
```

## 3. Check out the matching replay tool

These commands use the branch and commit containing the dense-aware replay helper. If the branch has since been removed, obtain that same commit by an approved repository checkout method instead; don't silently use an older helper.

```bash
cd "$WORK"
gh repo clone Archont561/ODM-conda odm-conda -- --branch arena/3f6e74f1-odm-conda
cd "$WORK/odm-conda"
git checkout --detach 46f3438f8dc66b6225066c995dd8061c0798b965
git rev-parse HEAD
pixi install --frozen
REPO="$PWD"
```

The displayed commit should be `46f3438f8dc66b6225066c995dd8061c0798b965`. This repository checkout is tooling, not the sealed candidate stack. `pixi install --frozen` uses the repository's own lock and may download its tool dependencies; do not edit either lock by hand.

## 4. Verify and replay the sealed bundle

```bash
MANIFEST_SHA=b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44
pixi run --frozen python scripts/private_odm_bundle.py summary \
  --bundle "$BUNDLE" --manifest-sha256 "$MANIFEST_SHA"
pixi run --frozen python scripts/private_odm_bundle.py replay \
  --bundle "$BUNDLE" --manifest-sha256 "$MANIFEST_SHA"
```

`summary` checks the externally anchored manifest and the hashes of all files in the sealed bundle. `replay` starts a loopback channel, creates a fresh temporary prefix and cache, installs the unchanged lock, compares the installed inventory with the sealed inventory, and invokes the dense research launcher's `--help`. Expect `PASS: 443 matching Conda identities and hashes` and `PASS: locked private replay and launcher; no release approval`. These checks validate package metadata/archives and launcher startup, **not every installed file byte**. The temporary replay prefix is removed on exit.

If you see a checksum mismatch, missing package, port conflict, or inventory mismatch, stop and preserve the error locally for investigation. Do not bypass a hash check, replace a package, edit the lock, or publish the bundle. External conda-forge downloads must remain available at the locked URLs.

## 5. Optional: run one real reconstruction on the VM

Step 4 is an installation and launcher smoke test; it **does not run an ODM reconstruction**. The following optional test uses the public COPR research dataset pinned by the hosted run. Review the dataset's CC BY-SA 4.0 attribution and usage terms first. Its GCP Z values are zero-valued with unestablished surveyed-elevation provenance, and this fixture sets synthetic camera locations and a synthetic 60 m altitude. It cannot prove natural ground zero, AGL conversion, datum correctness or vertical accuracy. Images, coordinates, project outputs and logs remain in `$WORK`; don't upload them unless separately authorized.

This step creates a **persistent** separate test prefix and a temporary loopback server. Run the block in one shell. It will stop the server on exit, but leaves `$WORK` and the prefix for inspection. `PROJ_NETWORK=OFF` is set for the reconstruction, not for the package download.

```bash
cd "$REPO"
mkdir -p "$WORK/vm-env"
cp "$BUNDLE/pixi.toml" "$BUNDLE/pixi.lock" "$WORK/vm-env/"
python3 -m http.server 48179 --bind 127.0.0.1 --directory "$BUNDLE/channel" > "$WORK/channel.log" 2>&1 &
CHANNEL_PID=$!
trap 'kill "$CHANNEL_PID" 2>/dev/null || true' EXIT
curl --fail --silent --retry 5 --retry-connrefused --retry-delay 1 \
  http://127.0.0.1:48179/linux-64/repodata.json > "$WORK/served-repodata.json" || { echo "Loopback channel failed to start" >&2; exit 1; }
kill -0 "$CHANNEL_PID" || { echo "Channel server exited; port may be in use" >&2; exit 1; }
cmp "$BUNDLE/channel/linux-64/repodata.json" "$WORK/served-repodata.json" || { echo "Unexpected loopback channel" >&2; exit 1; }
pixi install --manifest-path "$WORK/vm-env/pixi.toml" --locked
PREFIX="$WORK/vm-env/.pixi/envs/default"
```

Check the installed identities against the sealed inventory before processing. This command prints only the number of matching records:

```bash
PYTHONPATH="$REPO/scripts" pixi run --frozen python - "$BUNDLE" "$PREFIX" <<'PY'
import json
import sys
from pathlib import Path
from inventory_conda_environment import inventory
from private_odm_bundle import inventory_identities
bundle, prefix = map(Path, sys.argv[1:])
expected = inventory_identities(json.loads((bundle / 'conda-inventory.json').read_text()))
actual = inventory_identities(inventory(prefix))
if actual != expected:
    raise SystemExit('FAIL: installed inventory differs; do not run the fixture')
print(f'PASS: {len(actual)} matching Conda identities and hashes')
PY
```

Then fetch the pinned dataset and run one reconstruction; the fixture makes private copies of the input images and writes its project under `$WORK/experiment`:

```bash
git clone https://github.com/OpenDroneMap/odm_data_copr.git "$WORK/copr"
git -C "$WORK/copr" checkout --detach 97cd18478ca1885f5713a11bf98d4bf96308b399
export PROJ_NETWORK=OFF
export PROJ_DATA="$PREFIX/share/proj" PROJ_LIB="$PREFIX/share/proj"
"$PREFIX/bin/python" -s -E "$REPO/scripts/odm_registration_diagnostics.py" \
  --prefix "$PREFIX" --dataset "$WORK/copr" --work "$WORK/experiment" --repeats 1 \
  > "$WORK/fixture-report.log" 2>&1
python3 - "$WORK/fixture-report.log" <<'PYCODE'
import json
import sys
from pathlib import Path
prefix = 'REGISTRATION_DIAGNOSTIC_REPORT '
lines = [line[len(prefix):] for line in Path(sys.argv[1]).read_text().splitlines() if line.startswith(prefix)]
if len(lines) != 1:
    raise SystemExit('FAIL: expected exactly one diagnostic report')
report = json.loads(lines[0])
if report.get('attempted') != 1 or report.get('completed_reconstructions') != 1 or report.get('failures') != []:
    raise SystemExit('FAIL: reconstruction did not complete; inspect the local report')
print('PASS: one synthetic-GCP reconstruction completed')
PYCODE
```

The fixture must have `PROJ_DATA` and `PROJ_LIB` set **before its Python process starts**: it looks up EPSG codes before configuring the subprocess environment. The final `REGISTRATION_DIAGNOSTIC_REPORT` should show `attempted: 1`, `completed_reconstructions: 1`, and an empty `failures` list. Zero repeat-comparison samples are expected with one reconstruction. A nonzero command exit **or a reported failure** is a failed test. Coverage counts can differ and do not establish checkpoint accuracy.

Check the produced orthophoto as well; its GDAL JSON stays local because it can include geographic metadata:

```bash
ORTHO="$WORK/experiment/projects/repeat0/odm_orthophoto/odm_orthophoto.tif"
test -s "$ORTHO" || { echo "Orthophoto missing" >&2; exit 1; }
PROJ_DATA="$PREFIX/share/proj" PROJ_LIB="$PREFIX/share/proj" \
  "$PREFIX/bin/gdalinfo" -json -stats "$ORTHO" > "$WORK/orthophoto-info.json"
PYTHONPATH="$REPO/scripts" pixi run --frozen python - "$WORK/orthophoto-info.json" <<'PY'
import json
import sys
from odm_raster_sanity import validate
with open(sys.argv[1], encoding='utf-8') as stream:
    result = validate(json.load(stream))
print('PASS: orthophoto metadata/statistics sanity; bands:', len(result['bands']))
PY
kill "$CHANNEL_PID"
trap - EXIT
```

The fixture also checks that a single-band DSM exists and has the expected horizontal CRS. Orthophoto sanity checks dimensions, transform, CRS and band statistics, not visual quality. The selected VM, dataset and reconstruction may reveal failures not seen in the hosted run; don't equate a successful exit or mask coverage with surveyed accuracy.

## 6. After testing

Record the VM architecture, exact checkout commit, artifact and manifest hashes, pass/fail results and any sanitized failure category. Avoid sharing photos, raw coordinates, raw logs or the sealed bundle publicly. When no longer needed, remove `$WORK` using your organization's secure deletion policy and remove the temporary GitHub artifact after the owner has retained any authorized copy. Separate production-source, license and component-gate reviews still remain before publishing ODM.
