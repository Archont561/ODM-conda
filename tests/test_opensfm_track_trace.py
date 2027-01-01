import pytest
from opensfm_track_trace import summarize_tracks


def test_trace_counts_per_component_and_peers():
    observations = {'one': ['x', 'a', 'b'], 'two': ['x', 'a'], 'three': ['x', 'c']}
    models = [{'shots': ['a', 'b'], 'points': ['one']}, {'shots': ['c'], 'points': []}]
    result = summarize_tracks('x', observations, models)
    assert result['target_track_count'] == 3
    assert result['track_length_histogram'] == {'2': 2, '3': 1}
    assert result['coobserving_images'] == {'a': 2, 'b': 1, 'c': 1}
    assert result['models'][0]['registered_view_count_histogram'] == {'0': 1, '1': 1, '2': 1}
    assert result['models'][0]['tracks_with_at_least_two_registered_views'] == 1
    assert result['models'][0]['already_triangulated_target_tracks'] == 1
    assert result['models'][1]['eligible_but_not_in_model'] == 0
    with pytest.raises(ValueError):
        summarize_tracks('x', {'bad': ['a']}, [])
