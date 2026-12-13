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
