import math
import pytest
from odm_boruszyn_geometry_diagnostics import center, reconstruction_summary, inspect


def test_center_inverse_rodrigues():
    c = center({'rotation': [0, 0, math.pi/2], 'translation': [1, 0, 0]})
    assert c == pytest.approx([0, 1, 0], abs=1e-12)


def test_geometry_is_aggregate_only():
    data = [{'shots': {'sensitive.jpg': {'rotation': [0, 0, 0], 'translation': [1, 2, 3]},
                       'other.jpg': {'rotation': [0, 0, 0], 'translation': [2, 2, 3]}},
             'points': {'id': {'coordinates': [50, 60, 70]}}, 'cameras': {'private': {'width': 100, 'height': 80}}}]
    r = reconstruction_summary(data)
    assert r['nearest_camera_distance']['median'] == 1
    assert r['sparse_point_axis_spans'] == [0, 0, 0]
    assert 'sensitive' not in str(r) and 'private' not in str(r)
    with pytest.raises(ValueError):
        reconstruction_summary([{'points': {'p': {'coordinates': [0, 0, float('nan')]}}}])


def test_missing_private_inputs(tmp_path):
    r = inspect(tmp_path)
    assert not r['sparse']['present'] and not r['openmvs_scene']['present']
