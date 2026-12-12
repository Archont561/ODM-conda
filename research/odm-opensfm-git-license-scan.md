# ODM OpenSfM fork: pinned Git license scan

**Finding: the repository does not support a reliable single whole-package
license answer from its root label alone.** This is a technical source scan,
not a legal opinion, complete notice inventory or redistribution approval.

The [OpenDroneMap/OpenSfM](https://github.com/OpenDroneMap/OpenSfM) Git
repository was cloned privately, without recursively checking out submodules,
and checked out at the research recipe's exact commit
`c5328439465e6ace011f39077d1077d7b1cdd65d`. The clone was not committed or
uploaded. This is a scan of that pinned revision, **not** a scan of the latest
upstream default branch or the final package's full dependency closure.

`scripts/odm_opensfm_git_license_scan.py` compared each tracked regular file to
the Git tree blob and scanned complete UTF-8, non-NUL text for simple markers.
It checked **584 tracked files**: 527 text files and 57 skipped as non-UTF-8 or
containing NUL. The tree has one pybind11 gitlink at commit
`a2e59f0e7065404b44dfe92a28aca47ba1378dc4`, not scanned by this checkout;
vmem is a separately supplied build input, not a tracked file in this Git tree.
Exact paths, marker counts and notice-file hashes are in [metadata-only evidence](odm-opensfm-git-license-scan-evidence.json).
Marker matches are not classifications and no marker is not evidence of an
absent license or grant. Git SHA-1 blob checks establish correspondence with
the chosen tree, not authorship or rights. Binary files, trained vocabularies,
the SQLite data and untracked material are not analyzed as license text.

## Key observations

- Root `LICENSE` contains **GNU Affero General Public License version 3** text.
  Root `README.md` states ODM fork changes use AGPLv3 but also preserves the
  upstream statement that OpenSfM is BSD-style licensed. `setup.py` declares
  `BSD`. These observations do not establish a single SPDX expression for all
  code, data and dependencies or determine how each grant applies.
- `opensfm/src/third_party/akaze/LICENSE` contains BSD three-condition terms;
  `opensfm/src/third_party/vlfeat/COPYING` contains BSD two-condition terms.
  The repository also has local third-party provenance notes for gtest and
  OpenMVS. All applicable notices and modifications still require review.
- The separately pinned pybind11 source has a BSD three-condition license text.
  The research build's separately pinned vmem source metadata says GPLv3-or-later,
  while its README says GPLv3; file-level BSD/psutil provenance is separately
  discussed in [existing research](open-components-license-review.md#opensfm-asset-and-vmem-provenance-leads-2026-10-29).
  Neither separate input was scanned as part of this Git checkout.
- The sensor-data readme describes Simplified BSD and an initial contributor;
  SQLite contains additional data whose provenance and terms remain unresolved.
  The BoW/VLAD vocabulary files are binary and their training-data rights remain
  unresolved. See the [sensor overlap review](odm-sensor-source-overlap.md)
  and [full-asset research trial](opensfm-full-opencv413-trial.md).

## Reproduce and next steps

Obtain a private clone of the ODM fork at the pinned commit, then run:

```sh
pixi run --frozen python scripts/odm_opensfm_git_license_scan.py --checkout /private/OpenSfM
```

The tool rejects a different HEAD, modified tracked files, symlinks and unsupported
Git entries; it ignores untracked files and does not recurse into gitlinks.
Before publication, a qualified reviewer must establish the applicable file and
asset grants, provenance, full dependency and source closure, notices and
obligations for the **exact** selected artifact. The owner must separately review
all release gates. This scan does not change them or authorize publication.
