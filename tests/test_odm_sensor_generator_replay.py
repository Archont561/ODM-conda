import hashlib
import json
import sqlite3

import pytest

from common import ROOT, ScaffoldError
import odm_sensor_generator_replay as trial


def test_replay_order_precedence_and_malformed(tmp_path):
    path = tmp_path/'sample.sqlite'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS sensors (\n    id TEXT PRIMARY KEY NOT NULL,\n    focal REAL NOT NULL)')
        db.executemany('INSERT INTO sensors VALUES (?, ?)', [('a m', 1.0), ('b x', 2.0), ('c y', 3.0)])
    inputs = {'target': path.read_bytes(), 'opensfm_json': b'{"A M":1}',
              'alicevision': b'a;a m;99;first\nb;x;2;second\n',
              'additions': b'{"C Y":3}'}
    report = trial.replay(inputs)
    assert report['rows_and_insertion_order_equal'] and report['logical_dump_equal']
    assert report['target_rows'] == report['replayed_rows'] == 3
    inputs['alicevision'] += b'z;bad;not-a-number;label\n'
    with pytest.raises(ScaffoldError, match='Malformed'):
        trial.replay(inputs)


def test_compare_rejects_bad_hash_and_missing(tmp_path, monkeypatch):
    data = b'not a valid database'
    f = tmp_path/'source'
    f.write_bytes(data)
    monkeypatch.setattr(trial, 'INPUTS', {'target': ('0'*64, len(data))})
    monkeypatch.setattr(trial, 'GENERATOR_REFERENCE', (hashlib.sha256(data).hexdigest(), len(data)))
    with pytest.raises(ScaffoldError, match='SHA256'):
        trial.compare({'target': f, 'generator': f})
    with pytest.raises(ScaffoldError, match='five'):
        trial.compare({})


def test_recorded_replay_evidence():
    evidence = json.loads((ROOT/'research/odm-sensor-generator-replay-evidence.json').read_text())
    assert evidence['inputs'] == {k: {'sha256': v[0], 'size': v[1]} for k, v in trial.INPUTS.items()}
    assert evidence['generator_reference_only'] == {'sha256': trial.GENERATOR_REFERENCE[0], 'size': trial.GENERATOR_REFERENCE[1]}
    assert 'generator' not in evidence['inputs']
    assert evidence['target_rows'] == evidence['replayed_rows'] == 7523
    assert evidence['rows_and_insertion_order_equal'] and evidence['logical_dump_equal']
    assert evidence['target_sqlite_header_version'] == 3039004


def test_reference_must_be_verified_but_is_not_replay_input(tmp_path, monkeypatch):
    source = tmp_path/'reference.py'
    source.write_bytes(b'reference')
    monkeypatch.setattr(trial, 'INPUTS', {})
    monkeypatch.setattr(trial, 'GENERATOR_REFERENCE', (hashlib.sha256(b'reference').hexdigest(), 9))
    monkeypatch.setattr(trial, 'replay', lambda data: {'input_keys': sorted(data)})
    report = trial.compare({'generator': source})
    assert report['input_keys'] == []
    assert report['generator_reference_only']['sha256'] == hashlib.sha256(b'reference').hexdigest()
    source.write_bytes(b'tampered!')
    with pytest.raises(ScaffoldError, match='SHA256'):
        trial.compare({'generator': source})
