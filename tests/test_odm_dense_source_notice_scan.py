import io
import json
import tarfile

import pytest

from common import ROOT, ScaffoldError, sha256
from odm_dense_source_notice_scan import scan


def test_source_notice_scan_checks_archive_and_marks_header(tmp_path, monkeypatch):
    path = tmp_path / 'input.tar.gz'
    with tarfile.open(path, 'w:gz') as tar:
        for name, data in [('root/source.cpp', b'// All rights reserved\n// non-profit purposes\n'),
                           ('root/readme.txt', b'non-profit')]:
            member = tarfile.TarInfo(name)
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))
    monkeypatch.setitem(__import__('odm_dense_source_notice_scan').ARCHIVES,
                        'example', (sha256(path), 'root'))
    result = scan(path, 'example')
    assert result['regular_files'] == 2
    assert result['source_headers_scanned'] == 1
    assert result['marker_counts']['nonprofit'] == 1
    assert set(result['review_flag_paths']['source.cpp']) == {'nonprofit', 'reserved_rights'}
    path.write_bytes(b'tampered')
    with pytest.raises(ScaffoldError, match='archive'):
        scan(path, 'example')


def test_recorded_source_notice_scan_is_bounded_and_pinned():
    data = json.loads((ROOT / 'research/odm-dense-source-notice-scan-evidence.json').read_text())
    assert data['openmvs']['archive_sha256'] == '4701b4490c8036bc548f23b949d871bd2c133386051aad051d1f3de912b26014'
    assert data['eigen']['archive_sha256'] == 'a14492af4d1451a686caadbfd5047ca1216b8c66e71f0e8385afc4bb3ecdc7a3'
    assert data['openmvs']['source_headers_scanned'] == 314
    assert 'nonprofit' in data['openmvs']['review_flag_paths']['ports/siftgpu/source/src/SiftGPU.h']


def test_scan_uses_verified_snapshot_when_original_is_replaced(tmp_path, monkeypatch):
    import odm_dense_source_notice_scan as scanner

    path = tmp_path / 'input.tar.gz'

    def write_archive(data):
        with tarfile.open(path, 'w:gz') as tar:
            member = tarfile.TarInfo('root/source.cpp')
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))

    write_archive(b'// copyright')
    digest = sha256(path)
    monkeypatch.setitem(scanner.ARCHIVES, 'example', (digest, 'root'))
    real_inspect = scanner.inspect_archive

    def inspect_then_replace(snapshot, expected, root):
        inventory = real_inspect(snapshot, expected, root)
        write_archive(b'// non-profit')
        return inventory

    monkeypatch.setattr(scanner, 'inspect_archive', inspect_then_replace)
    result = scanner.scan(path, 'example')
    assert sha256(path) != digest
    assert result['archive_sha256'] == digest
    assert result['marker_counts']['nonprofit'] == 0
    assert result['marker_counts']['copyright'] == 1


def test_scan_rejects_snapshot_modification(tmp_path, monkeypatch):
    import odm_dense_source_notice_scan as scanner

    path = tmp_path / 'input.tar.gz'
    with tarfile.open(path, 'w:gz') as tar:
        member = tarfile.TarInfo('root/source.cpp')
        member.size = 1
        tar.addfile(member, io.BytesIO(b'x'))
    monkeypatch.setitem(scanner.ARCHIVES, 'example', (sha256(path), 'root'))
    real_scan = scanner.scan_snapshot

    def scan_then_modify(snapshot, root, expected, inventory):
        result = real_scan(snapshot, root, expected, inventory)
        snapshot.write_bytes(b'changed')
        return result

    monkeypatch.setattr(scanner, 'scan_snapshot', scan_then_modify)
    with pytest.raises(ScaffoldError, match='snapshot changed'):
        scanner.scan(path, 'example')
