import hashlib
import struct

import pytest

import fpcfilter_small_cloud_experiment as experiment
from common import ScaffoldError


def test_candidate_requires_exact_digest_and_anchors(monkeypatch):
    text = '''            PointCloud pointCloud(file.points);
            size_t count = 3;
            count = (size_t)meanK + 1;
if (distances[i] < threshold) {
if (distances[i] < threshold) {
'''
    with pytest.raises(ScaffoldError):
        experiment.candidate(text)
    monkeypatch.setattr(experiment, 'PINNED', hashlib.sha256(text.encode()).hexdigest())
    result = experiment.candidate(text)
    assert 'file.points.size() < 2' in result
    assert 'std::min<size_t>(3, np)' in result
    assert 'std::min<size_t>((size_t)meanK + 1, np)' in result
    assert result.count('stdev == 0.0 && std::isfinite(threshold)') == 2
    missing = text.replace('            size_t count = 3;', '')
    monkeypatch.setattr(experiment, 'PINNED', hashlib.sha256(missing.encode()).hexdigest())
    with pytest.raises(ScaffoldError):
        experiment.candidate(missing)


def test_ply_fixture_and_output_order(tmp_path):
    source = tmp_path/'fixture.ply'
    experiment.write_ply(source, [(1., 2., 3.)], False)
    assert b'format ascii 1.0' in source.read_bytes()
    experiment.write_ply(source, [(1., 2., 3.)], True)
    assert b'property float32 nz' in source.read_bytes()
    # FPCFilter writes normals before color and stores RGB as red, blue, green.
    source.write_bytes(b'ply\nformat binary_little_endian 1.0\nelement vertex 1\nend_header\n' +
                       struct.pack('<6f4B', 1., 2., 3., 0., 0., 1., 255, 32, 128, 3))
    assert experiment.read_ply(source, True) == [(1., 2., 3., 255, 128, 32, 0., 0., 1., 3)]
    source.write_bytes(source.read_bytes()[:-1])
    with pytest.raises(RuntimeError):
        experiment.read_ply(source, True)


def test_validation_rejects_candidate_all_point_loss():
    report = {'sixteen_plain': {'cases': {'std5_threads2': {'runs': {
        'original': {'returncode': 0, 'output_points': 0},
        'candidate': {'returncode': 0, 'output_points': 0}}, 'same_records': True}}}}
    with pytest.raises(RuntimeError, match='discarded all'):
        experiment.validate(report)


def test_validation_rejects_matching_empty_ordinary_cloud():
    report = {'seventeen_plain': {'cases': {'std5_threads2': {'runs': {
        'original': {'returncode': 0, 'output_points': 0},
        'candidate': {'returncode': 0, 'output_points': 0}}, 'same_records': True}}}}
    with pytest.raises(RuntimeError, match='emptied'):
        experiment.validate(report)
