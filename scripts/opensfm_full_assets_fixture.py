#!/usr/bin/env python3
"""Research-only full OpenSfM vocabulary and SQLite smoke checks, not rights approval."""
from __future__ import annotations

import argparse
import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

SQLITE_SHA256 = '45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31'


def verify_sensor_db(path: Path, expected_sha256: str = SQLITE_SHA256) -> tuple[str, float]:
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing or unsafe sensor database')
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_sha256:
        raise ValueError('Unexpected sensor database bytes')
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
        if connection.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise ValueError('Sensor database integrity check failed')
        row = connection.execute('SELECT id, focal FROM sensors ORDER BY id LIMIT 1').fetchone()
        if not row or not isinstance(row[0], str) or not isinstance(row[1], (int, float)):
            raise ValueError('Sensor database lacks a numeric example')
        return row[0], float(row[1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='site-packages directory containing opensfm')
    root = parser.parse_args().root.resolve()
    sys.path.insert(0, str(root))
    import numpy as np
    from opensfm import bow, context, sensors

    if not Path(context.__file__).resolve().is_relative_to(root):
        raise ValueError('OpenSfM was imported outside the selected prefix')
    key, focal = verify_sensor_db(Path(context.SENSOR_DATA_DB))
    database = sensors.sensor_data()
    if key not in database or database[key] != focal:
        raise ValueError('OpenSfM did not load the expected SQLite sensor entry')
    config = {'feature_type': 'HAHOG', 'feature_root': True, 'hahog_normalize_to_uchar': True,
              'bow_file': 'bow_hahog_root_uchar_10000.npz', 'vlad_file': 'bow_hahog_root_uchar_64.npz'}
    for loader, count in ((bow.load_bow_words_and_frequencies, 10000),
                          (bow.load_vlad_words_and_frequencies, 64)):
        words, frequencies = loader(config)
        if (words.shape != (count, 128) or frequencies.shape != (count,)
                or words.dtype != np.float32 or not np.isfinite(words).all()
                or not np.isfinite(frequencies).all() or not (frequencies > 0).all()):
            raise ValueError('Unexpected vocabulary arrays')
    words, frequencies = bow.load_bow_words_and_frequencies(config)
    index = bow.BagOfWords(words, frequencies)
    nearest = index.map_to_words(words[:1], 1)
    if nearest.shape != (1, 1) or not 0 <= int(nearest[0, 0]) < len(words):
        raise ValueError('BoW nearest-neighbour lookup failed')
    print('PASS: research OpenSfM SQLite lookup and vocabulary loading; not rights or full feature validation')


if __name__ == '__main__':
    main()
