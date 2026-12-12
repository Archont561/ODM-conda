#!/usr/bin/env python3
"""Compare pinned OpenSfM SQLite/JSON with historical AliceVision metadata.

Results are aggregate comparisons, not provenance, ownership or license decisions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
import tarfile
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from common import ScaffoldError, fail_cli, sha256
from opensfm_graph_policy import PRIMARY
from tetraflow_source_receipt import inspect_archive

ALICE_SHA256 = '86969c1eed031294065f65d94a49d83560f78c7524f18a04eee24dbce3fc316e'
SQLITE_SHA256 = '45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31'
JSON_SHA256 = 'ecc564167bb1e7f01648094a5a9a1a3f43d7b00b3bd9afa0afca2913fd2620d8'
ROOT_NAME = 'OpenSfM-c5328439465e6ace011f39077d1077d7b1cdd65d'


def analyze(rows: list, slim_data: dict, lines: str) -> dict:
    sqlite, slim, alice = {}, {}, {}
    for key, value in rows:
        if not isinstance(key, str) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ScaffoldError('Invalid SQLite sensor row')
        key = key.lower()
        if key in sqlite:
            raise ScaffoldError('SQLite sensor key collision')
        sqlite[key] = value
    for key, value in slim_data.items():
        if not isinstance(key, str) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ScaffoldError('Invalid JSON sensor row')
        key = key.lower()
        if key in slim:
            raise ScaffoldError('JSON sensor key collision')
        slim[key] = value
    duplicates = invalid = 0
    for line in lines.splitlines():
        parts = line.strip().split(';')
        if len(parts) != 4:
            invalid += 1
            continue
        make, model, focal, source = parts
        try:
            number = float(focal)
        except ValueError:
            invalid += 1
            continue
        if not make or not model or not math.isfinite(number):
            invalid += 1
            continue
        key = (model if model.lower().startswith(make.lower()) else make + ' ' + model).lower()
        if key in alice:
            duplicates += 1
            continue
        alice[key] = (number, source)
    common = {key for key, value in slim.items() if key in sqlite and sqlite[key] == value}
    extra = {key: value for key, value in sqlite.items() if key not in slim}
    matched = {key for key, value in extra.items() if key in alice and alice[key][0] == value}
    labels = Counter()
    for key in matched:
        labels.update(label.strip() for label in alice[key][1].split(',') if label.strip())
    return {'sqlite_rows': len(rows), 'sqlite_unique_normalized_keys': len(sqlite),
            'json_normalized_keys': len(slim), 'json_exact_matches_in_sqlite': len(common),
            'sqlite_only_keys': len(extra), 'alicevision_normalized_keys': len(alice),
            'alicevision_ignored_duplicate_keys': duplicates, 'alicevision_invalid_rows': invalid,
            'sqlite_only_exact_matches_in_alicevision': len(matched),
            'sqlite_only_unmatched': len(extra) - len(matched),
            'matched_alicevision_source_labels': dict(sorted(labels.items()))}


def snapshot(source: Path, destination: Path, digest: str) -> None:
    if source.is_symlink() or not source.is_file():
        raise ScaffoldError('Unsafe source input')
    with source.open('rb') as incoming, destination.open('xb') as target:
        size = 0
        while block := incoming.read(1024 * 1024):
            size += len(block)
            if size > 1024 * 1024 * 1024:
                raise ScaffoldError('Source input exceeds size limit')
            target.write(block)
    if sha256(destination) != digest:
        raise ScaffoldError('Source input hash mismatch')


def review(opensfm: Path, alicevision: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix='odm-sensor-review-') as temporary:
        root = Path(temporary)
        archive, alice = root/'opensfm.tar.gz', root/'alicevision.db'
        snapshot(opensfm, archive, PRIMARY['sha256'])
        snapshot(alicevision, alice, ALICE_SHA256)
        inventory = inspect_archive(archive, PRIMARY['sha256'], ROOT_NAME)
        selected = {}
        with tarfile.open(archive, 'r:gz') as stream:
            for name, digest in (('opensfm/data/sensor_data.sqlite', SQLITE_SHA256),
                                 ('opensfm/data/sensor_data.json', JSON_SHA256)):
                member = stream.getmember(ROOT_NAME + '/' + name)
                file = stream.extractfile(member)
                if file is None:
                    raise ScaffoldError('Missing database source member')
                with file:
                    content = file.read()
                if hashlib.sha256(content).hexdigest() != digest or inventory['files'][name]['sha256'] != digest:
                    raise ScaffoldError('Unexpected OpenSfM sensor data')
                selected[name] = content
        database = root/'sensor.sqlite'
        database.write_bytes(selected['opensfm/data/sensor_data.sqlite'])
        with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as connection:
            if connection.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                raise ScaffoldError('Sensor SQLite integrity check failed')
            rows = connection.execute('SELECT id, focal FROM sensors').fetchall()
        slim = json.loads(selected['opensfm/data/sensor_data.json'])
        if not isinstance(slim, dict):
            raise ScaffoldError('Invalid OpenSfM sensor JSON')
        result = analyze(rows, slim, alice.read_text(encoding='utf-8'))
        if sha256(archive) != PRIMARY['sha256'] or sha256(alice) != ALICE_SHA256:
            raise ScaffoldError('Source snapshot changed during review')
        return {'opensfm_archive_sha256': PRIMARY['sha256'], 'sqlite_sha256': SQLITE_SHA256,
                'sensor_json_sha256': JSON_SHA256, 'alicevision_database_sha256': ALICE_SHA256,
                'comparison': result,
                'scope': 'aggregate content matches and source-label counts; not proof of copying, provenance or rights'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--opensfm', required=True, type=Path)
    parser.add_argument('--alicevision', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(review(args.opensfm, args.alicevision), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
