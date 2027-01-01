import hashlib
import json

import pytest

from common import ROOT, ScaffoldError
import odm_sensor_dronedb_identity as identity


def test_snapshots_and_identity_fail_closed(tmp_path, monkeypatch):
    values = {'opensfm_sqlite': b'sqlite', 'dronedb_sqlite': b'sqlite',
              'dronedb_generator': b'generator', 'dronedb_root_license': b'license'}
    paths = {}
    for name, data in values.items():
        path = tmp_path / name
        path.write_bytes(data)
        paths[name] = path
    monkeypatch.setattr(identity, 'INPUTS', {name: (hashlib.sha256(data).hexdigest(), len(data)) for name, data in values.items()})
    result = identity.compare(paths)
    assert result['sqlite_byte_identical']
    assert result['sqlite_git_blob_sha1'] == hashlib.sha1(b'blob 6\0sqlite').hexdigest()
    paths['dronedb_sqlite'].write_bytes(b'tamper')
    with pytest.raises(ScaffoldError, match='SHA256'):
        identity.compare(paths)
    paths['dronedb_sqlite'].unlink()
    paths['dronedb_sqlite'].symlink_to(paths['opensfm_sqlite'])
    with pytest.raises(ScaffoldError, match='unsafe'):
        identity.compare(paths)
    with pytest.raises(ScaffoldError, match='four'):
        identity.compare({})


def test_saved_identity_evidence_is_anchored():
    evidence = json.loads((ROOT/'research/odm-sensor-dronedb-identity-evidence.json').read_text())
    assert evidence['sqlite_byte_identical'] is True
    assert evidence['sqlite_git_blob_sha1'] == 'eae1209623283452e4d9d4d7836d0453d5802b45'
    assert evidence['inputs'] == {k: {'sha256': v[0], 'size': v[1]} for k, v in identity.INPUTS.items()}
