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
