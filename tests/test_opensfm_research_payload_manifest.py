import pytest

from common import ScaffoldError
from opensfm_research_payload_manifest import PREVIOUS_PACKAGE_SHA256, manifest, member_records


def index():
    names = ('python', 'numpy', 'ceres-solver', 'suitesparse', 'gflags', 'glog',
             'libgomp', 'rasterio', 'rawpy')
    return {'name': 'opensfm-odm', 'version': '0.5.2', 'build_number': 5,
            'build': 'research_opencv413_pm1_873e7db_5', 'subdir': 'linux-64',
            'license': 'LicenseRef-Unreviewed',
            'depends': [*names, 'py-opencv >=4.13,<4.14']}


def test_manifest_contains_hashes_not_contents():
    data = manifest(index(), {'bin/tool': b'\x7fELFsecret', 'data/x.sqlite': b'SQLite format 3\0xyz'},
                    {'info/index.json': b'private index contents'}, '1' * 64)
    assert data['payload_count'] == 2 and data['info_count'] == 1
    assert data['payload'][0]['kind'] == 'elf'
    assert data['payload'][1]['kind'] == 'sqlite'
    assert 'secret' not in str(data) and 'private index contents' not in str(data)


def test_manifest_rejects_wrong_identity_or_unsafe_paths():
    payload, info = {'bin/a': b'a'}, {'info/index.json': b'index'}
    with pytest.raises(ScaffoldError, match='previously recorded'):
        manifest(index(), payload, info, PREVIOUS_PACKAGE_SHA256)
    with pytest.raises(ScaffoldError, match='distinct'):
        manifest(index() | {'build': 'research_opencv413_873e7db_5'}, payload, info, '1' * 64)
    with pytest.raises(ScaffoldError, match='license'):
        manifest(index() | {'license': 'BSD'}, payload, info, '1' * 64)
    with pytest.raises(ScaffoldError, match='Unsafe'):
        member_records({'bin/a\nsecret': b'a'})
    with pytest.raises(ScaffoldError, match='Unsafe'):
        member_records({'../escape': b'a'})


def test_hosted_pm1_manifest_is_anchored_and_bounded():
    import hashlib
    import json
    from common import ROOT
    from opensfm_assets_fixture import ASSETS

    report = json.loads((ROOT/'research/opensfm-full-pm1-payload-manifest.json').read_text())
    canonical = json.dumps(report, sort_keys=True, separators=(',', ':')).encode()
    assert hashlib.sha256(canonical).hexdigest() == '5ad9d1c89a8f7ba7f23ecd92ffa841e7b844d3cb634d2f260c81991c30c68201'
    assert report['package']['sha256'] == '79f98f17e8d517d3cd9a22c7c77209e8e2b54dba5990286c69d318f17a74703f'
    assert report['package']['build'] == 'research_opencv413_pm1_873e7db_5'
    assert report['payload_count'] == len(report['payload']) == 134
    assert report['info_count'] == len(report['info']) == 9
    assert sum(entry['kind'] == 'elf' for entry in report['payload']) == 8
    entries = {entry['path']: entry for entry in report['payload']}
    for name, digest in ASSETS.items():
        assert entries['lib/python3.12/site-packages/opensfm/' + name]['sha256'] == digest
    db = entries['lib/python3.12/site-packages/opensfm/data/sensor_data.sqlite']
    assert db['sha256'] == '45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31'
    assert db['kind'] == 'sqlite'
    assert report['validation']['fresh_retest'] == 'passed'
