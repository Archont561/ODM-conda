# Full OpenSfM SQLite sensor database: source-label overlap

**The origin and distribution rights of the database remain unresolved.** This
reproducible comparison expands the earlier [sensor composition investigation](open-components-license-review.md#sensor-database-composition-investigation).
The exact SQLite bytes retained by the [full-asset research trial](opensfm-full-opencv413-trial.md)
and the OpenSfM JSON were extracted from their SHA256-verified archive. They
were compared locally to a SHA256-verified historical AliceVision
[`cameraSensors.db` at `b369311`](https://github.com/alicevision/AliceVision/blob/b36931179c2299801ace912ac98561daa3f18456/src/aliceVision/sensorDB/cameraSensors.db).
[Metadata-only evidence](odm-sensor-source-overlap-evidence.json) records input
hashes and aggregate counts, not the database rows. Neither database was
committed or uploaded.

- The SQLite contains **7,523** unique normalized keys. The JSON has **3,708**
  normalized keys, all matching SQLite values; SQLite has **3,815** other keys.
- The historical AliceVision file yields **7,445** normalized keys after
  retaining the first valid occurrence; 27 duplicate keys were ignored.
  **3,814 of the 3,815 SQLite keys absent from JSON** (50.7% of all 7,523
  SQLite rows) match its normalized key and numeric value. The single unmatched
  SQLite key is `hasselblad l2d-20c`, with focal value `17.5`; the historical
  AliceVision input has no `l2d-20c` substring. Matching is evidence of overlap,
  **not proof of direct copying**, source lineage, database rights or authority
  to sublicense.
- The matching historical AliceVision rows contain multiple source labels.
  The evidence counts label **occurrences** among the 3,814 matches; a row can
  have more than one label, and spelling variants are left separate. The
  largest include `devicespecifications` (1,834), `digicamdb` (716), `dpreview`
  (714), `imaging-resource` (572), `usercontribution` (412), and `dxomark`
  (354). These are labels supplied by that historical file, not independently
  verified attribution, and do not establish any of those sources' terms.

AliceVision's historical [`COPYING.md`](https://github.com/alicevision/AliceVision/blob/b36931179c2299801ace912ac98561daa3f18456/COPYING.md)
states that AliceVision is licensed under MPL 2.0 and also lists other terms;
this project-level statement does not itself establish the grants or database
rights of every labelled data source or of the OpenSfM SQLite derivative. The
file inspected has SHA256
`68e89d38eddeb310d502d9b62544dd0727d6a6b9813e9734499801451ada1702`.
The earlier OpenSfM sensor readme's Simplified BSD assertion likewise does not
by itself establish rights for the SQLite-only entries. No legal conclusion is
made about the database as a whole or whether any particular entry is protected.

## Historical DroneDB identity follow-up

The SQLite in ODM OpenSfM's [2022-12-13 import](https://github.com/OpenDroneMap/OpenSfM/commit/cca015d1b11c276d1ff61526b0d460f6544c7c7b)
is **byte-identical** to `sensor_data.sqlite` already present in
[DroneDB/ddb_data at `0b07fa8`](https://github.com/DroneDB/ddb_data/commit/0b07fa8a7ee693e4f341455045ec813adb43513b)
on 2022-11-29. Both are 483,328 bytes, SHA256
`45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31`
and Git blob ID `eae1209623283452e4d9d4d7836d0453d5802b45`. The pinned fork
retains those same SQLite bytes. The earlier DroneDB data repository's
[LICENSE.md at `0b07fa8`](https://github.com/DroneDB/ddb_data/blob/0b07fa8a7ee693e4f341455045ec813adb43513b/LICENSE.md)
contains MPL 2.0 text, SHA256
`86299535d4d06830eb8e53a37d074d7b51345eedfbe7edd89a1656bf35077662`.
This is meaningful project-level evidence relevant to review, not by itself a
determination of the SQLite's effective grant, third-party data rights, or the
legal obligations of redistribution.

A [DroneDB generator at `c4e2659`](https://github.com/DroneDB/DroneDB/blob/c4e2659e14e4f09a6341677f66c441f6d22f4f99/scripts/create_sensor_data.py),
committed 2022-11-29 at 18:26 UTC, predates the database update at 18:30 UTC.
Its SHA256 is `0da673e74a7ffc7b3a3c68ace85ea521dee5cb7c25063d24a5cc4957a6b1714c`.
The script refers to OpenSfM JSON and AliceVision data via moving branch URLs,
then adds local DroneDB data with first-source precedence. Its make/model rule
resembles the comparison above. This is a contemporaneous possible generation
path, **not proof that this particular script execution produced those exact
SQLite bytes**, or that the referenced branch snapshots match our historical
inputs. It does not resolve underlying contributions, permissions, attribution
or database rights. The older MPL notice and newer fork's BSD/AGPL statements
must be considered with the exact chain of rights by qualified review.

An independent reviewer supplied an offline replay claim. We separately
reimplemented the pinned generator's merge logic against the hash-verified
OpenSfM JSON, historical AliceVision file and DroneDB local additions at the
same 2022 generator commit. The replay produced **7,523 rows in exactly the
same rowid order**, and the same SQLite logical dump as the pinned database.
The additions file is 34 bytes, SHA256
`4e08c335d8341e67abdef2db967f95651a7ea02362fc639be3b477040077e610`;
its matching `hasselblad l2d-20c` value accounts for the earlier unmatched
row in this replay. [Replay evidence](odm-sensor-generator-replay-evidence.json)
contains only hashes, counts and comparison results; no source input or database
is published. The replay rejects malformed focal rows rather than reproducing
the upstream script's ambiguous error handling, and no such rows occurred in
these inputs. It does not execute or interpret the downloaded generator: that
file is verified by SHA256 as a **reference only**, not a data input driving the
reimplementation. A correct reference hash verifies identity, not that the
reimplementation is faithful; the code and its limits must be reviewed.

This establishes **logical equivalence for these particular pinned inputs**, not
that the historical generator execution actually used them, that the result is
byte-reproducible, or that contributions are licensed. The generator's branch
URLs were not pinned; a current branch's content or availability must not be
used as a substitute for the 2022 inputs. Preserve the original readme and
attribution; if needed, supply an accurate separate explanation rather than
silently replacing or editing an upstream notice. Qualified review of the
applicable grants, attribution and source obligations remains open.

Reproduce the logical check locally with the five hash-matched files:

```sh
pixi run --frozen python scripts/odm_sensor_generator_replay.py \
  --target /private/sensor_data.sqlite \
  --opensfm-json /private/sensor_data.json \
  --alicevision /private/cameraSensors.db \
  --additions /private/ddb_sensor_data.json \
  --generator /private/create_sensor_data.py
```

The four exact local inputs can be checked without exporting the database:

```sh
pixi run --frozen python scripts/odm_sensor_dronedb_identity.py \
  --opensfm-sqlite /private/opensfm-sensor.sqlite \
  --dronedb-sqlite /private/dronedb-sensor.sqlite \
  --dronedb-generator /private/create_sensor_data.py \
  --dronedb-root-license /private/LICENSE.md
```

The [metadata-only evidence](odm-sensor-dronedb-identity-evidence.json)
records hashes, lengths and equality, not sensor rows or the SQLite files.
Input identity and dates do not establish authorship or a legal grant.

## Reproduce locally

With the two separately obtained files kept in private storage:

```sh
pixi run --frozen python scripts/odm_sensor_source_overlap.py \
  --opensfm /private/opensfm-pinned.tar.gz \
  --alicevision /private/cameraSensors.db
```

The tool verifies input hashes and SQLite integrity. It lowercases SQLite and
JSON keys; for each AliceVision row it uses the model alone **if the lowercased
model starts with the lowercased make**, otherwise it joins make, a space and
model, then lowercases. It retains the first valid row for each normalized key.
The final join requires exact equality of both the normalized key and numeric
value; it is not an arbitrary substring/containment join. It emits only aggregate
counts and source labels. Different normalization, duplicate handling, parsing,
input versions or join policies can produce different results. The starts-with
rule is a deliberate heuristic, not a general camera-name equivalence rule;
always prepending `make + ' ' + model` would change the counts. Snapshot checks
do not establish who authored data or its license. No owner release gate changes
follow.

## Next steps

A qualified reviewer should assess provenance, grants and obligations for the
actual SQLite, the labelled contributing sources and the intended distribution;
consider a separately reviewed replacement only if its functional and source
requirements can be met. In parallel, review vocabulary training data and
rights, then validate the exact selected OpenSfM package and its dependency
closure. Do not assume a metadata label clears a dataset.
