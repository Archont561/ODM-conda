import pytest
from common import ScaffoldError
from odm_boruszyn_fusion_trace import FIELDS, instrument_text, parse_trace, parse_roi_trace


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


def test_roi_trace_reports_only_flag_and_counts():
    r = parse_roi_trace('/private/image\nBORUSZYN_ROI_TRACE_V1 before=346 requested=1 applied=1 after=15\n')
    assert r['runs'] == [{'before': 346, 'requested': True, 'applied': True, 'after': 15}]
    assert '/private' not in str(r)
    assert not parse_roi_trace('BORUSZYN_ROI_TRACE_V1 before=1 requested=2 applied=1 after=0')['present']
