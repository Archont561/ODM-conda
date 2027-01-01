import pytest
from common import ScaffoldError
from odm_boruszyn_fusion_trace import FIELDS, instrument_text, parse_trace


def test_trace_parser_only_fixed_numbers_and_no_path():
    line = 'BORUSZYN_FUSION_TRACE_V1 ' + ' '.join(f'{name}={i}' for i, name in enumerate(FIELDS))
    result = parse_trace('private /secret/path\n'+line+'\n')
    assert result['present'] and result['runs'][0]['seed_pixels'] == 0
    assert result['runs'][0]['prior_guard_rejected'] == len(FIELDS)-1
    assert '/secret' not in str(result)
    assert not parse_trace('BORUSZYN_FUSION_TRACE_V1 seed_pixels=3')['present']


def test_instrumentation_refuses_unpinned_source():
    with pytest.raises(ScaffoldError):
        instrument_text('not pinned source')
