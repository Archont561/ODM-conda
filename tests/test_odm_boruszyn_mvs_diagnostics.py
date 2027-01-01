import pytest
from odm_boruszyn_mvs_diagnostics import summarize_scene, summarize_depthmaps


def test_scene_summary_contains_no_ids_or_names():
    scene = {'images': [{'id': 7, 'name': '/private/image'}, {'id': 8}],
             'vertices': [{'views': [{'image_id': 0}, {'image_id': 1}]}, {'views': [{'image_id': 0}]}]}
    result = summarize_scene(scene)
    assert result['observations_total'] == 3
    assert result['observations_per_image'] == {'min': 1, 'median': 1.5, 'max': 2}
    assert result['vertices_with_two_or_more_views'] == 1
    assert result['unknown_view_ids_count'] == 0 and result['images_without_observations'] == 0
    assert '/private' not in str(result)


def test_empty_depthmaps_do_not_invent_observations():
    report = summarize_depthmaps([], None, None)
    assert report['files'] == 0 and report['positive_fraction_over_readable_pixels'] is None


def test_scene_requires_expected_structure():
    with pytest.raises((ValueError, KeyError)):
        summarize_scene(None)
