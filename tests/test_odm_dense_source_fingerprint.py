import io
import tarfile

import pytest

from common import ScaffoldError, sha256
from odm_dense_source_fingerprint import fingerprint_inputs
from openmvs_graph_policy import fingerprint_tree


def archive(path, name, content):
    with tarfile.open(path, 'w:gz') as out:
        record = tarfile.TarInfo('root/' + name)
        record.size = len(content)
        out.addfile(record, io.BytesIO(content))


def test_dense_fingerprint_checks_archives_and_composed_tree(tmp_path, monkeypatch):
    mvs, eigen = tmp_path / 'mvs.tgz', tmp_path / 'eigen.tgz'
    archive(mvs, 'source.cpp', b'hello')
    archive(eigen, 'Eigen/Core', b'header')
    tree = tmp_path / 'expected'
    (tree / '_external/eigen/Eigen').mkdir(parents=True)
    (tree / 'source.cpp').write_bytes(b'hello')
    (tree / '_external/eigen/Eigen/Core').write_bytes(b'header')
    expected = fingerprint_tree(tree)
    monkeypatch.setattr('odm_dense_source_fingerprint.OPENMVS_SHA256', sha256(mvs))
    monkeypatch.setattr('odm_dense_source_fingerprint.EIGEN_SHA256', sha256(eigen))
    monkeypatch.setattr('odm_dense_source_fingerprint.DENSE_INPUT_TREE', expected)
    assert fingerprint_inputs(mvs, eigen) == expected
    monkeypatch.setattr('odm_dense_source_fingerprint.DENSE_INPUT_TREE', (1, '0' * 64))
    with pytest.raises(ScaffoldError, match='input tree'):
        fingerprint_inputs(mvs, eigen)
    eigen.write_bytes(b'changed')
    with pytest.raises(ScaffoldError, match='archive'):
        fingerprint_inputs(mvs, eigen)
