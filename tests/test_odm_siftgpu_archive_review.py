import hashlib
import io
import json
import tarfile

import pytest

from common import ROOT, ScaffoldError, sha256
import odm_siftgpu_archive_review as review


def make_archive(path, entries):
    with tarfile.open(path, 'w:gz') as out:
        for name, content in entries.items():
            member = tarfile.TarInfo('root/ports/siftgpu/' + name)
            member.size = len(content)
            out.addfile(member, io.BytesIO(content))


def test_review_anchors_subtree_and_compares_metadata(tmp_path, monkeypatch):
    path = tmp_path / 'source.tar.gz'
    make_archive(path, {'source/LICENSE': b'educational, research and non-profit purposes',
                        'vcpkg.json': b'{"license":"BSD-3-Clause"}',
                        'source/src/example.cpp': b'educational, research and non-profit purposes'})
    digest = sha256(path)
    monkeypatch.setitem(review.ARCHIVES, 'openmvs.tar.gz', (digest, 'root'))
    result = review.review(path)
    assert result['subtree_file_count'] == 3
    assert result['grant_phrase_file_count'] == 2
    assert result['vcpkg_declared_license'] == 'BSD-3-Clause'
    text = b'educational, research and non-profit purposes'
    blob = hashlib.sha1(b'blob ' + str(len(text)).encode() + b'\0' + text).hexdigest()
    assert result['files']['ports/siftgpu/source/LICENSE']['git_blob_sha1'] == blob
    path.write_bytes(b'wrong')
    with pytest.raises(ScaffoldError, match='archive'):
        review.review(path)


def test_review_scans_snapshot_after_original_replacement(tmp_path, monkeypatch):
    path = tmp_path / 'source.tar.gz'
    make_archive(path, {'source/LICENSE': b'educational, research and non-profit purposes',
                        'vcpkg.json': b'{"license":"BSD-3-Clause"}'})
    digest = sha256(path)
    monkeypatch.setitem(review.ARCHIVES, 'openmvs.tar.gz', (digest, 'root'))
    inspect = review.inspect_archive

    def replace_original(snapshot, expected, root):
        result = inspect(snapshot, expected, root)
        path.write_bytes(b'replacement')
        return result

    monkeypatch.setattr(review, 'inspect_archive', replace_original)
    result = review.review(path)
    assert sha256(path) != digest
    assert result['archive_sha256'] == digest
    assert result['grant_phrase_file_count'] == 1


def test_evidence_includes_grant_and_inconsistent_declaration():
    evidence = json.loads((ROOT/'research/odm-siftgpu-archive-review-evidence.json').read_text())
    assert evidence['archive_sha256'] == '4701b4490c8036bc548f23b949d871bd2c133386051aad051d1f3de912b26014'
    assert (evidence['subtree_file_count'], evidence['grant_phrase_file_count']) == (43, 36)
    assert evidence['vcpkg_declared_license'] == 'BSD-3-Clause'
    assert evidence['files']['ports/siftgpu/source/LICENSE']['grant_phrase_match']
    assert not evidence['files']['ports/siftgpu/vcpkg.json']['grant_phrase_match']


def test_recorded_provenance_counts_and_pinned_archive_agree():
    inventory = json.loads((ROOT/'research/odm-siftgpu-archive-review-evidence.json').read_text())
    history = json.loads((ROOT/'research/odm-siftgpu-provenance-evidence.json').read_text())
    assert history['pinned_archive_sha256'] == inventory['archive_sha256']
    assert history['github_recursive_tree_truncated'] is False
    assert history['archive_subtree_files'] == history['pinned_tree_matching_blobs'] == len(inventory['files']) == 43
    assert history['same_as_introduction_blobs'] == 42
    assert history['changed_blobs'] == ['ports/siftgpu/source/CMakeLists.txt']
