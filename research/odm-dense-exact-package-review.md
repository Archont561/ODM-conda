# Exact dense research bundle: package metadata and source-review triage

This is **not a legal opinion, corresponding-source verification, production
recipe, or publication approval**. [Hosted run 49022239522](https://github.com/Archont561/ODM-conda/actions/runs/49022239522)
downloaded the previously authorized temporary research bundle to an ephemeral
runner, verified its independently anchored manifest and every sealed file,
and compared all 17 local package identity/hash records against its sealed
443-package installed inventory. It read each `.conda` package's own index and
counted files at three conventional notice locations. No binary, source archive,
image, or dataset was uploaded by this review run. Exact hashes and counts are
in [sanitized evidence](odm-dense-exact-package-metadata-evidence.json).

This inspection is for the **exact research bundle** independently exercised
in the [user-reported VM run](odm-dense-vm-report-summary.md); the VM report was
not independently reproduced by this review. Metadata counts only establish that
files exist at certain paths, not what their contents mean, whether they are
complete, or whether a binary's source is lawful and complete. A zero in any
one column does **not** mean there is no notice at another path. In particular,
Python wheels often put license files under `.dist-info/licenses` rather than
`share/licenses`.

| Local package | Candidate build | Declared license metadata | `info/licenses` / `share/licenses` / `.dist-info/licenses` files |
| --- | --- | --- | --- |
| dem2mesh | `research_873e7db_1` | GPL-3.0-or-later AND GPL-2.0-or-later AND BSD-3-Clause AND MIT | 8 / 8 / 0 |
| dem2points | `research_873e7db_2` | GPL-3.0-only AND BSD-3-Clause AND MIT | 3 / 3 / 0 |
| fastrasterfilter | `research_873e7db_2` | AGPL-3.0-only AND MIT | 4 / 4 / 0 |
| fpcfilter | `research_873e7db_1` | GPL-3.0-only AND BSD-2-Clause AND MIT | 5 / 5 / 0 |
| mvs-texturing-odm | `research_873e7db_2` | BSD-3-Clause AND BSD-2-Clause AND Zlib AND MPL-2.0 AND LicenseRef-COLAMD AND LicenseRef-SuperLU AND MIT | 21 / 21 / 0 |
| odm-dense-research | `research_cpu_split_b0f4dca_6` | LicenseRef-Unreviewed | 0 / 0 / 0 |
| odm-orthophoto | `candidate_opencv413_873e7db_3` | AGPL-3.0-only AND MIT | 2 / 2 / 0 |
| odm-research-codem | `research_b0f4dca_1` | LicenseRef-Unreviewed | 0 / 0 / 1 |
| odm-research-pillow-jxl-plugin | `research_vendor_scope_873e7db_3` | LicenseRef-Unreviewed | 0 / 0 / 1 |
| odm-research-pygltflib | `research_b0f4dca_1` | LicenseRef-Unreviewed | 0 / 0 / 1 |
| odm-research-pyodm | `research_b0f4dca_1` | LicenseRef-Unreviewed | 0 / 0 / 1 |
| odm-research-pysolar | `research_b0f4dca_1` | LicenseRef-Unreviewed | 0 / 0 / 1 |
| openmvs-dense-research | `research_cpucompat_873e7db_3` | LicenseRef-Unreviewed | 5 / 0 / 0 |
| openpointclass-research | `research_873e7db_1` | LicenseRef-Unreviewed | 5 / 0 / 0 |
| opensfm-scoped-odm | `research_opencv413_873e7db_0` | LicenseRef-Unreviewed | 0 / 8 / 0 |
| poissonrecon-odm | `research_873e7db_3` | MIT AND BSD-3-Clause AND Libpng AND Zlib | 16 / 16 / 0 |
| renderdem | `research_873e7db_1` | AGPL-3.0-only AND MIT | 3 / 3 / 0 |

Nine local packages declare `LicenseRef-Unreviewed`. The ODM application has no
files in the three counted locations; investigate its actual payload and source
obligations rather than concluding that no notices are present. The five Python
research packages each have one `.dist-info/licenses` file, but that does not
prove complete third-party attribution. Registered-component approvals and
published build identities do **not** transfer to these research/candidate
builds. `mvs-texturing-odm` explicitly declares two `LicenseRef` terms whose
meaning and source obligations still require review. Neither the 426 other
installed identities nor the build-time closure were inspected by this run.

## Source correspondence and decisions still needed

- ODM's research recipe pins commit `47f41f1f2d09f7c15dff33dd3c15ab29c8a97d45`
  and five patches. Establish that the exact distributed source, patches,
  build tooling and notices correspond to the actual installed bytes and all
  applicable dependency obligations. The metadata-only inspection does not do so.
- Dense OpenMVS uses the TetraFlow alternative pinned in its research recipe,
  with separate Eigen and local patches. Its named-directory and link-map guards
  are bounded checks, not independent verification of all authorship, retained
  code or a complete source offer. Review upstream provenance and all build and
  runtime inputs, including Eigen and CGAL, before selecting a release source.
- Scoped OpenSfM is built from a **modified reduced source** plus separately
  pinned pybind11 and vmem, and omits certain assets and modes. Review both
  original and retained source provenance, removed assets, modifications,
  remaining sensor data, vmem terms, notices and complete source obligations.
  The raw source build intermediates were discarded from the bundle run; the
  package hash alone is not proof of exact corresponding-source completeness.
- JPEG XL's research build involves a modified source preparation and Rust
  dependencies. Its project grant, individual crates, native libraries,
  notices, image rights and corresponding-source handoff need qualified review;
  see [third-party source triage](pillow-jxl-third-party-source-review.md).
- Review OpenPointClass and any retained model separately; the bounded
  no-classification research path does not clear a model or source license.
  Review MVE/texturing, Poisson, renderdem and the other exact local variants,
  and then the locked external/runtime and build dependency closure.

The recorded source URLs and hashes in recipes identify inputs to research
build scripts, not owner approval, evidence of complete corresponding source,
or a guarantee that a future rebuild is byte-identical. Use a qualified
reviewer and owner to make and document decisions for the final exact artifacts;
no registry or publication gate was changed.
