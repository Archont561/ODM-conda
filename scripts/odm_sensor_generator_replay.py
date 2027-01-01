#!/usr/bin/env python3
"""Compare a bounded offline generator reimplementation to a pinned SQLite.

No data, database or upstream script is emitted or executed. Logical equality
is not proof of historical execution, byte reproducibility, or rights.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from pathlib import Path

from common import ScaffoldError, fail_cli
from odm_sensor_dronedb_identity import snapshot

INPUTS = {
    'target': ('45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31', 483328),
    'opensfm_json': ('ecc564167bb1e7f01648094a5a9a1a3f43d7b00b3bd9afa0afca2913fd2620d8', 118478),
    'alicevision': ('86969c1eed031294065f65d94a49d83560f78c7524f18a04eee24dbce3fc316e', 366193),
    'additions': ('4e08c335d8341e67abdef2db967f95651a7ea02362fc639be3b477040077e610', 34),
}
GENERATOR_REFERENCE = ('0da673e74a7ffc7b3a3c68ace85ea521dee5cb7c25063d24a5cc4957a6b1714c', 2120)


def replay(data: dict[str, bytes]) -> dict:
    sensors = {}
    for key, value in json.loads(data['opensfm_json']).items():
        sensors[key.lower()] = value
    malformed = 0
    for line in data['alicevision'].decode('utf-8').split('\n'):
        parts = line.strip().lower().split(';')[:3]
        if len(parts) != 3:
            continue
        make, model, value = parts
        try:
            number = float(value)
        except ValueError:
            # Unlike the upstream script's ambiguous malformed-row behavior,
            # stop rather than carry over a previous value.
            malformed += 1
            continue
        key = model if model.startswith(make) else make + ' ' + model
        if key not in sensors:
            sensors[key] = number
    if malformed:
        raise ScaffoldError('Malformed focal values prevent faithful replay')
    for key, value in json.loads(data['additions']).items():
        if key.lower() not in sensors:
            sensors[key.lower()] = value
    with tempfile.TemporaryDirectory(prefix='opensfm-sensor-replay-') as temp:
        target = Path(temp)/'target.sqlite'
        target.write_bytes(data['target'])
        with sqlite3.connect(target.resolve().as_uri() + '?mode=ro', uri=True) as original, sqlite3.connect(':memory:') as rebuilt:
            rebuilt.execute('CREATE TABLE IF NOT EXISTS sensors (\n    id TEXT PRIMARY KEY NOT NULL,\n    focal REAL NOT NULL)')
            rebuilt.executemany('INSERT INTO sensors (id, focal) values (?, ?)', sensors.items())
            rebuilt.commit()
            old_rows = original.execute('SELECT id, focal FROM sensors ORDER BY rowid').fetchall()
            new_rows = rebuilt.execute('SELECT id, focal FROM sensors ORDER BY rowid').fetchall()
            old_dump, new_dump = list(original.iterdump()), list(rebuilt.iterdump())
    return {'schema_version': 1,
            'scope': 'offline reimplementation; metadata only; no historical execution, byte reproduction or rights claim',
            'inputs': {name: {'sha256': digest, 'size': size} for name, (digest, size) in INPUTS.items()},
            'target_rows': len(old_rows), 'replayed_rows': len(new_rows),
            'rows_and_insertion_order_equal': old_rows == new_rows,
            'logical_dump_equal': old_dump == new_dump,
            'target_sqlite_header_version': int.from_bytes(data['target'][96:100], 'big'),
            'local_sqlite_version': sqlite3.sqlite_version}


def compare(paths: dict[str, Path]) -> dict:
    if set(paths) != set(INPUTS) | {'generator'}:
        raise ScaffoldError('Expected all five exact inputs')
    snapshot(paths['generator'], GENERATOR_REFERENCE)
    result = replay({name: snapshot(paths[name], spec) for name, spec in INPUTS.items()})
    result['generator_reference_only'] = {'sha256': GENERATOR_REFERENCE[0], 'size': GENERATOR_REFERENCE[1]}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (*INPUTS, 'generator'):
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare({name: getattr(args, name) for name in (*INPUTS, 'generator')}), indent=2, sort_keys=True))


if __name__ == '__main__':
    fail_cli(main)
