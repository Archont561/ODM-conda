# Scoped OpenSfM OpenCV 4.13 research identity

The bounded CPU dense stack uses OpenMVS with `libopencv >=4.13,<4.14`,
but the checked-in scoped OpenSfM recipe declares OpenCV 4.12. The existing
private staging tool makes a disposable 4.13 copy; it is not appropriate to
silently call that staged copy a production package. The staging tool now also
assigns the OpenSfM copy the explicit private build string
`research_opencv413_${{ hash }}_0`, distinct in name from the original
`research_${{ hash }}_0`. This is an identification improvement, not proof that
the older rendered builds had colliding hashes. Source recipe and release gates
remain unchanged. The private bundle builder checks the package's exact name,
version, platform, build-string pattern and 4.13 Python OpenCV run constraint
before its existing audit. This metadata check does not establish ELF linkage.

Local rattler render produced `research_opencv413_873e7db_0` and showed 4.13
host/run declarations. A separate local render of dense OpenMVS showed the
same declared `libopencv >=4.13,<4.14` range. Rendering does not solve the
transitive graph, establish compatible binaries or test integration.

[Hosted run 49007241107](https://github.com/Archont561/ODM-conda/actions/runs/49007241107)
built the reduced-source scoped OpenSfM 4.13 candidate, fresh-retested its
package, verified the 4.13 metadata and passed the existing scoped research
package audit. [Exact sanitized evidence](opensfm-opencv413-identity-evidence.json)
records hashes. The temporary package, sources and outputs were discarded; none
was uploaded. Prior dense ODM integrations used earlier identities and do not
validate this new build. The follow-up joint solve and relocated no-overlay smoke are described below;
a durable reviewed candidate remains necessary.

This remains **local-only research**, not a production recipe, license
conclusion or publication approval. OpenSfM's omitted vocabulary/database and
remaining assets, vmem and pybind sources, OpenMVS/TetraFlow provenance, and
the complete third-party closure and notices still require review. No owner
release gates are changed. OpenMVS' earlier dense package has its own pinned
source, patches, native fixture and link-map evidence; matching a declared
OpenCV range to OpenSfM is not a substitute for testing their final binaries
together. See [CPU dense release plan](odm-cpu-dense-release-candidate.md).

## Joint private solve and bounded ODM smoke

[Run 49008223540](https://github.com/Archont561/ODM-conda/actions/runs/49008223540)
rebuilt the private package set, including scoped OpenSfM with the new identity,
CPU dense OpenMVS and ODM build 6. It solved **443 Conda identities**, checked
the local packages against the initial installed inventory, and replayed the
unchanged lock in a fresh relocated prefix with the same identities and hashes.
No source or binary overlay was applied. A single COPR reconstruction using
synthetic camera positions/altitude and four zero-valued controls completed with
3D model and report skipped. Its DSM was readable and four withheld positions
had valid pixels; its four-band orthophoto passed bounded GDAL metadata and
statistics checks. The withheld positions are coverage probes, not independent
survey elevations. This is not visual quality or geographic-accuracy evidence.

[Sanitized evidence](odm-dense-new-abi-solve-evidence.json) records exact
package and lock hashes. The built OpenSfM package hash differs from the prior
standalone run; identical build labels do not prove identical bytes. This new
solve is neither a release lock nor a retained binary bundle: packages, lock,
inputs and outputs were discarded and none was uploaded. One scene does not
validate full ODM or reliability. Rights, corresponding source, a durable reviewed
candidate and owner-controlled release gates remain open.
