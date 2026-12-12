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
validate this new build. A fresh joint solve and relocated no-overlay dense
orthophoto/DSM run are still required, with exact package and lock retention in
owner-controlled storage if and when authorized.

This remains **local-only research**, not a production recipe, license
conclusion or publication approval. OpenSfM's omitted vocabulary/database and
remaining assets, vmem and pybind sources, OpenMVS/TetraFlow provenance, and
the complete third-party closure and notices still require review. No owner
release gates are changed. OpenMVS' earlier dense package has its own pinned
source, patches, native fixture and link-map evidence; matching a declared
OpenCV range to OpenSfM is not a substitute for testing their final binaries
together. See [CPU dense release plan](odm-cpu-dense-release-candidate.md).
