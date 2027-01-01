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


def test_split_annotations_and_refuse_oversize():
    from odm_fpc_spacing_real import annotation_records
    report = {'original_input_points': 64, 'settings': {'meank': 16}, 'odm_spacing': 0.02,
              'cases': {'64': {'input_points': 64, 'variants': {'unseeded_shared': {'1': {'runs': 1}}}}}}
    records = annotation_records('repeat_1', report)
    assert [row['kind'] for row in records] == ['metadata', 'summary', 'variant']
    assert records[-1]['threads'] == 1
    with pytest.raises(ValueError):
        annotation_records('private_path', report)
    report['cases']['64']['variants']['unseeded_shared']['1']['spacing_frequencies'] = {'x'*4000: 1}
    with pytest.raises(ValueError, match='safe size'):
        annotation_records('repeat_1', report)
