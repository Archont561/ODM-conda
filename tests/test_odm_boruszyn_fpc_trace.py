import pytest
from common import ScaffoldError
from odm_boruszyn_fpc_trace import FIELDS, instrument_text, parse_filter_settings, parse_trace


def test_log_parser_does_not_return_private_paths():
    text = ('*** FPCFilter - v0.2 ***\n input = /private/cloud.ply\n std = 5\n meanK = 16\n concurrency = 2\n'
            ' ?> Skipping crop\n ?> Skipping sampling\n -> Statistical filtering\n ?> Pipeline done in 1s')
    r = parse_filter_settings(text)
    assert r == {'available': True, 'std': 5., 'meank': 16, 'concurrency': 2,
                 'crop_skipped': True, 'sampling_skipped': True, 'statistical_filtering': True}
    assert '/private' not in str(r)
    assert not parse_filter_settings(text.replace('Skipping crop', 'Cropping'))['available']


def test_trace_numeric_allowlist_and_source_guard():
    line = 'BORUSZYN_FPC_TRACE_V1 ' + ' '.join(f'{f}={i}' for i, f in enumerate(FIELDS))
    assert parse_trace(line)['runs'][0]['requested'] == 1
    assert not parse_trace('BORUSZYN_FPC_TRACE_V1 points=2')['present']
    with pytest.raises(ScaffoldError):
        instrument_text('not pinned source')


def test_synthetic_fixture_is_header_counted(tmp_path):
    from odm_boruszyn_fpc_replay import fixture, ply_count
    path = tmp_path/'fixture.ply'
    fixture(path, 16)
    assert ply_count(path) == 16
    assert ply_count(tmp_path/'missing.ply') is None
