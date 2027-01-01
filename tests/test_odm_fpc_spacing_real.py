import pytest
from odm_fpc_spacing_real import summarize


def test_summarize_aggregates_without_exposing_fingerprints():
    rows = [{'spacing': 0.3, 'modes': 1, 'sample_hash': 25, 'bag_hash': 26,
             'output_hash': 'private', 'output_points': 4},
            {'spacing': 0.3, 'modes': 2, 'sample_hash': 27, 'bag_hash': 26,
             'output_hash': 'private', 'output_points': 4}]
    result = summarize(rows)
    assert result['spacing_frequencies'] == {'0.3': 2}
    assert result['modal_bin_frequencies'] == {'1': 1, '2': 1}
    assert result['unique_sample_sequences'] == 2
    assert result['unique_sample_multisets'] == 1
    assert 'private' not in str(result)
    with pytest.raises(ValueError):
        summarize([])
