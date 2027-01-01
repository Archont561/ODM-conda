"""Aggregate-only cloud diagnostics reject unusable bounds."""
import pytest
from odm_boruszyn_cloud_diagnostics import cloud_summary, pdal_summary


def test_cloud_summary_reports_only_spans():
    result = cloud_summary({'num_points': 2, 'bounds': {'minx': 12, 'maxx': 13,
        'miny': 20, 'maxy': 22, 'minz': 50, 'maxz': 55}})
    assert result == {'point_count': 2, 'axis_spans': {'x': 1, 'y': 2, 'z': 5}}


def test_cloud_summary_rejects_invalid_bounds():
    with pytest.raises(ValueError):
        cloud_summary({'num_points': 0})
    with pytest.raises(ValueError):
        cloud_summary({'num_points': 2, 'bounds': {'minx': 0, 'maxx': float('inf')}})


def test_empty_cloud_is_observed_not_falsely_validated():
    assert pdal_summary({'num_points': 0}) == {'point_count': 0, 'empty': True}
    with pytest.raises(ValueError):
        cloud_summary({'num_points': 0})
