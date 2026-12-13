import hashlib
import json

import pytest

from common import ROOT, ScaffoldError
import opensfm_private_candidate_inventory as inv


def make_prefix(path, name='sample', digest='a'*64):
    meta = path/'conda-meta'
    meta.mkdir(parents=True)
    (meta/'record.json').write_text(json.dumps({'name': name, 'version': '1.0', 'build': 'h_0',
        'subdir': 'linux-64', 'sha256': digest, 'license': 'MIT',
        'url': 'https://private.example/token?secret=secret', 'files': ['private/path']}))
    return path


def test_prefix_inventory_sanitizes_and_rejects_missing_hash(tmp_path):
    prefix = make_prefix(tmp_path/'prefix')
    result = inv.prefix_inventory(prefix)
    assert result == [{'name': 'sample', 'version': '1.0', 'build': 'h_0', 'subdir': 'linux-64', 'sha256': 'a'*64, 'license': 'MIT'}]
    assert 'secret' not in json.dumps(result)
    (prefix/'conda-meta'/'record.json').write_text(json.dumps({'name': 'sample', 'version': '1', 'build': 'x', 'subdir': 'linux-64'}))
    with pytest.raises(ScaffoldError, match='SHA256'):
        inv.prefix_inventory(prefix)


def test_capture_checks_notices_identity_and_prefixes(tmp_path, monkeypatch):
    package = tmp_path/'trial.conda'
    package.write_bytes(b'not an actual archive')
    dirs = [make_prefix(tmp_path/name) for name in ('build', 'host', 'runtime')]
    payload = {'share/licenses/opensfm-odm/' + name: (ROOT/'research/notices'/name).read_bytes() for name in inv.NOTICES}
    sensor = b'synthetic sensor database'
    payload['lib/python3.12/site-packages/opensfm/data/sensor_data.sqlite'] = sensor
    monkeypatch.setattr(inv, 'SENSOR_SQLITE_SHA256', hashlib.sha256(sensor).hexdigest())
    index = {'name': 'opensfm-odm', 'version': '0.5.2', 'build_number': 5, 'subdir': 'linux-64',
             'build': 'research_notices_opencv413_test_5', 'license': 'LicenseRef-Unreviewed',
             'depends': ['python', 'numpy', 'py-opencv', 'ceres-solver', 'suitesparse', 'gflags', 'glog', 'libgomp', 'rasterio', 'rawpy']}
    (dirs[2]/'conda-meta'/'record.json').write_text(json.dumps({'name': 'opensfm-odm', 'version': '0.5.2', 'build': index['build'], 'subdir': 'linux-64', 'sha256': hashlib.sha256(package.read_bytes()).hexdigest()}))
    monkeypatch.setattr(inv, 'read_package', lambda _: ({'info/index.json': json.dumps(index).encode()}, payload))
    monkeypatch.setattr(inv, 'verify_payload', lambda *_: None)
    report = inv.capture(package, *dirs)
    assert report['package']['sha256'] == hashlib.sha256(package.read_bytes()).hexdigest()
    assert report['notice_hashes'] == inv.NOTICES
    assert set(report['environments']) == {'build', 'host', 'runtime'}
    assert 'not proven' in report['scope']
    with pytest.raises(ScaffoldError, match='distinct'):
        inv.capture(package, dirs[0], dirs[0], dirs[2])
    sensor_path = 'lib/python3.12/site-packages/opensfm/data/sensor_data.sqlite'
    payload[sensor_path] = b'tampered'
    with pytest.raises(ScaffoldError, match='sensor database'):
        inv.capture(package, *dirs)
    payload[sensor_path] = sensor
    (dirs[2]/'conda-meta'/'record.json').write_text(json.dumps({'name': 'other', 'version': '0.5.2', 'build': index['build'], 'subdir': 'linux-64', 'sha256': hashlib.sha256(package.read_bytes()).hexdigest()}))
    with pytest.raises(ScaffoldError, match='Runtime metadata'):
        inv.capture(package, *dirs)
    (dirs[2]/'conda-meta'/'record.json').write_text(json.dumps({'name': 'opensfm-odm', 'version': '0.5.2', 'build': index['build'], 'subdir': 'linux-64', 'sha256': hashlib.sha256(package.read_bytes()).hexdigest()}))
    payload.pop('share/licenses/opensfm-odm/' + next(iter(inv.NOTICES)))
    with pytest.raises(ScaffoldError, match='notice'):
        inv.capture(package, *dirs)
    index['build'] = 'production_5'
    with pytest.raises(ScaffoldError, match='private'):
        inv.capture(package, *dirs)
