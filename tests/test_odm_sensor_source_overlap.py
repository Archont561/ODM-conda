import json
import math

import pytest

from common import ROOT, ScaffoldError
from odm_sensor_source_overlap import analyze, snapshot


def test_normalization_first_occurrence_and_aggregate_labels():
    rows = [('maker model', 4.0), ('other x', 6.0), ('unmatched z', 8.0)]
    slim = {'Maker MODEL': 4.0}
    lines = ('other;other x;6;one,two\n'
             'OTHER;X;7;ignored\n'
             'irrelevant;r;broken;one\n')
    result = analyze(rows, slim, lines)
    assert result['json_exact_matches_in_sqlite'] == 1
    assert result['sqlite_only_keys'] == 2
    assert result['sqlite_only_exact_matches_in_alicevision'] == 1
    assert result['sqlite_only_unmatched'] == 1
    assert result['alicevision_ignored_duplicate_keys'] == 1
    assert result['alicevision_invalid_rows'] == 1
    assert result['matched_alicevision_source_labels'] == {'one': 1, 'two': 1}


def test_invalid_and_ambiguous_sensor_rows_fail():
    with pytest.raises(ScaffoldError, match='collision'):
        analyze([('A', 1), ('a', 1)], {}, '')
    with pytest.raises(ScaffoldError, match='collision'):
        analyze([], {'A': 1, 'a': 2}, '')
    with pytest.raises(ScaffoldError, match='Invalid SQLite'):
        analyze([('a', math.nan)], {}, '')


def test_snapshot_rejects_wrong_hash_and_symlink(tmp_path):
    path = tmp_path/'data'
    path.write_bytes(b'data')
    with pytest.raises(ScaffoldError, match='hash'):
        snapshot(path, tmp_path/'snapshot', '0' * 64)
    link = tmp_path/'link'
    link.symlink_to(path)
    with pytest.raises(ScaffoldError, match='Unsafe'):
        snapshot(link, tmp_path/'snapshot2', '0' * 64)


def test_recorded_sensor_overlap_matches_full_trial_asset():
    evidence = json.loads((ROOT/'research/odm-sensor-source-overlap-evidence.json').read_text())
    trial = json.loads((ROOT/'research/opensfm-full-opencv413-trial-evidence.json').read_text())
    assert evidence['sqlite_sha256'] == trial['candidate']['sqlite_sha256']
    result = evidence['comparison']
    assert result['sqlite_rows'] == 7523
    assert result['json_normalized_keys'] == result['json_exact_matches_in_sqlite'] == 3708
    assert result['sqlite_only_keys'] == 3815
    assert result['sqlite_only_exact_matches_in_alicevision'] == 3814
    assert result['sqlite_only_unmatched'] == 1
    assert result['matched_alicevision_source_labels']['devicespecifications'] == 1834


def test_review_with_verified_synthetic_sources(tmp_path, monkeypatch):
    import hashlib
    import io
    import sqlite3
    import tarfile
    import odm_sensor_source_overlap as scanner

    sensor = tmp_path/'source.sqlite'
    with sqlite3.connect(sensor) as connection:
        connection.execute('CREATE TABLE sensors (id TEXT, focal REAL)')
        connection.executemany('INSERT INTO sensors VALUES (?, ?)', [('a x', 1.0), ('b y', 2.0)])
    sqlite_data = sensor.read_bytes()
    json_data = b'{"A X": 1.0}'
    archive = tmp_path/'opensfm.tar.gz'
    with tarfile.open(archive, 'w:gz') as out:
        for name, data in [('opensfm/data/sensor_data.sqlite', sqlite_data),
                           ('opensfm/data/sensor_data.json', json_data)]:
            member = tarfile.TarInfo('root/' + name)
            member.size = len(data)
            out.addfile(member, io.BytesIO(data))
    alice = tmp_path/'alice.db'
    alice.write_text('b;y;2.0;test-source\n')
    monkeypatch.setitem(scanner.PRIMARY, 'sha256', hashlib.sha256(archive.read_bytes()).hexdigest())
    monkeypatch.setattr(scanner, 'SQLITE_SHA256', hashlib.sha256(sqlite_data).hexdigest())
    monkeypatch.setattr(scanner, 'JSON_SHA256', hashlib.sha256(json_data).hexdigest())
    monkeypatch.setattr(scanner, 'ALICE_SHA256', hashlib.sha256(alice.read_bytes()).hexdigest())
    monkeypatch.setattr(scanner, 'ROOT_NAME', 'root')
    report = scanner.review(archive, alice)
    assert report['comparison']['sqlite_only_exact_matches_in_alicevision'] == 1
    assert report['comparison']['matched_alicevision_source_labels'] == {'test-source': 1}
