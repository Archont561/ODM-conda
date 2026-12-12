# PR 122 VM verification: source-graph follow-up

The user-supplied VM report describes an independent attempt; its supporting
`pr122-verification-evidence.json` was not provided. Treat its results as
reported, not independently verified. It reports 308 unique dependency
archives hash-checked, four reconstructed prefixes matching captured identities,
and OpenSfM configuration plus 7/97 compilation units, but no completed
package, package audit or binary comparison. The reported toolchain and solver
workaround are observations from that VM, not general solver guarantees.

## Two distinct OpenMVS graphs

The report compared the dense alternative with
`openmvs_graph_policy.RESEARCH_EXPECTED_TREE` (3,297 files,
`25a71e02cecf70460d78543c104d8d14e9c5b65456183e96c1674d696f60d217`).
That policy belongs to the *historical* `8e4c5f31` source graph with VCG and
Eigen, not the dense alternative. The dense recipe instead pins OpenMVS
`0aebb63a` and Eigen `7176ae16`; it does not declare VCG. Applying the
historical tree fingerprint to this alternative cannot diagnose a defect or
prove missing inputs in the alternative.

A local independent derivation downloaded those two recipe-pinned archives,
verified SHA256 `4701b4490c8036bc548f23b949d871bd2c133386051aad051d1f3de912b26014`
and `a14492af4d1451a686caadbfd5047ca1216b8c66e71f0e8385afc4bb3ecdc7a3`,
then safely extracted OpenMVS and overlaid Eigen at `_external/eigen` as in the
recipe. The **pre-patch** tree had 2,269 files and fingerprint
`8226c1ae5d9231d0742bf44f01c50553804227439a47d75ed18e158b4f3a88e3`.
Reproduce with `scripts/odm_dense_source_fingerprint.py --openmvs <archive>
--eigen <archive>`. The fingerprint covers sorted relative file names and file
SHA256 values, not modes, empty directories, metadata or subsequent mutations.
It is a new derived reference for the pinned input archives, **not** a tree
hash captured during the original build and not proof of binary correspondence.
The builder also changes source files and applies three patches; those post-patch
bytes and the entire executed build remain to be independently anchored.

## Scoped OpenSfM: full versus reduced tree

The VM report identifies the 877-file `ce4bb056...` graph as reduced. The
repository defines it as `EXPECTED_RESEARCH_TREE` in `opensfm_graph_policy.py`,
whereas the bundle build uses `opensfm_reduced_candidate.make_candidate` and
`opensfm_reduced_recipe.prepare`, whose generated builder requires
`verify_reduced_opensfm_research_tree`: **874 files**,
`74c5be8ef66a189a8001816e7564e6b83144856dff176ca2674798f7b809b6d9`.
A local reconstruction from hash-verified OpenSfM, pybind11 and vmem archives,
the reduced candidate and recipe patch passed that reduced-tree check. The
candidate archive SHA256 was
`3f36288338532cee3bf5797b3031868b06b0a29eeb1adbd44905f1f3bf2f2fef`.
This does **not** verify that the VM compiled the reduced tree; its report calls
the non-reduced verifier. Nor does it establish native binary correspondence.

## Build scripts and remaining gaps

The hosted bundle build [run 49013355604](https://github.com/Archont561/ODM-conda/actions/runs/49013355604)
records checkout commit `b765091406574fe088657743615be8b7389cd7a7`. At that
commit, the repository's dense builder SHA256 is
`7fdc65e75cc742fa0b8641bd254abddc03f5c9dae9fff4205f775eb38b8c6c37`;
the base OpenSfM builder SHA256 is
`6d218fd535d3990e312fd5c021a09c93e47f329af51dbd881125db7d67b48993`.
The latter is transformed by the reduced-candidate preparation; a local
regeneration produced builder SHA256
`48f75bea2782a282001bfa0ff813cb6a38a941cd4ae1bc31b45670589092bf0c`.
The checkout and deterministic regeneration support tracing inputs, but no
original generated script hash was captured at execution; these hashes alone
cannot prove what executed. Original effective compiler flags, environment,
and complete source/tool closure remain unverified.

Next, request the missing sanitized VM evidence; reproduce the **correct**
reduced and dense trees in isolated environments, verify all archive and script
hashes, record actual flags and environment through an allowlist, and run full
twice-repeated builds with audits and complete ELF comparisons. Keep raw
binaries and source private, and do not infer rights or release approval.
