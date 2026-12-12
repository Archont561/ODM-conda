import io
import json
import tarfile

import pytest

from common import ROOT, ScaffoldError, sha256
from opensfm_assets_fixture import ASSETS
import odm_opensfm_asset_notice_review as review


def write_archive(path, members):
    with tarfile.open(path, 'w:gz') as archive:
        for name, data in members.items():
            item = tarfile.TarInfo('root/' + name)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))


def test_review_selected_bytes_and_rejects_changed_archive(tmp_path, monkeypatch):
    path = tmp_path/'source.tar.gz'
    write_archive(path, {'LICENSE': b'GNU AFFERO GENERAL PUBLIC LICENSE',
                         'setup.py': b'license="BSD" data/sensor_data.json data/camera_calibration.yaml',
                         'opensfm/data/sensor_data.readme.txt': b'Simplified BSD license Gregor Brdnik digicamdb.com',
                         'opensfm/data/sensor_data.json': b'{}',
                         'opensfm/data/camera_calibration.yaml': b'{}'})
    monkeypatch.setitem(review.PRIMARY, 'sha256', sha256(path))
    monkeypatch.setattr(review, 'SOURCE_ROOT', 'root')
    result = review.review(path)
    assert all(result['observations'].values())
    assert set(result['files']) == review.REVIEW_FILES
    path.write_bytes(b'tampered')
    with pytest.raises(ScaffoldError, match='archive'):
        review.review(path)


def test_evidence_links_source_hashes_to_audited_assets():
    data = json.loads((ROOT/'research/odm-opensfm-asset-notice-evidence.json').read_text())
    assert data['archive_sha256'] == '2bd9ec9ed20c5b426ff2808734e0a8849e2375038e378105f97128e48d704f8e'
    assert all(data['observations'].values())
    for name in ('data/sensor_data.json', 'data/camera_calibration.yaml'):
        assert data['files']['opensfm/' + name]['sha256'] == ASSETS[name]


def test_review_uses_snapshot_if_original_changes(tmp_path, monkeypatch):
    path = tmp_path/'source.tar.gz'
    write_archive(path, {'LICENSE': b'GNU AFFERO GENERAL PUBLIC LICENSE',
                         'setup.py': b'license="BSD"',
                         'opensfm/data/sensor_data.readme.txt': b'Simplified BSD license',
                         'opensfm/data/sensor_data.json': b'{}',
                         'opensfm/data/camera_calibration.yaml': b'{}'})
    digest = sha256(path)
    monkeypatch.setitem(review.PRIMARY, 'sha256', digest)
    monkeypatch.setattr(review, 'SOURCE_ROOT', 'root')
    inspect = review.inspect_archive

    def replace_original(snapshot, expected, root):
        result = inspect(snapshot, expected, root)
        path.write_bytes(b'replacement')
        return result

    monkeypatch.setattr(review, 'inspect_archive', replace_original)
    result = review.review(path)
    assert sha256(path) != digest
    assert result['archive_sha256'] == digest
    assert result['observations']['root_license_mentions_affero']
