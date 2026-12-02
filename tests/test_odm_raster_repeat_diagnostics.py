import pytest
from odm_raster_repeat_diagnostics import summarize_differences, summarize_signal_trace


def test_per_run_summary_preserves_outliers_and_mask_edge_counts():
    result = summarize_differences([0, -1.1, 3, .2], [False, True, False, False], [0, .1, 2.2, .3])
    assert result['count'] == 4 and result['median_m'] == pytest.approx(.1)
    assert result['p95_abs_m'] == 3 and result['max_abs_m'] == 3
    assert result['over_1m_count'] == 2 and result['over_1m_near_mask_edge_count'] == 1
    assert result['max_sample_baseline_relief_3x3_m'] == 2.2
    assert summarize_differences([], [], [])['max_abs_m'] is None
    with pytest.raises(ValueError, match='lengths'):
        summarize_differences([1], [], [])


def test_signal_trace_redacts_paths_arguments_and_nonallowlisted_programs():
    trace = '10 execve("/private/DensifyPointCloud", ["private-coordinates"], 0) = 0\n10 --- SIGSEGV {si_addr=0x123456} ---\n11 execve("/secret/untrusted", [], 0) = 0\n11 --- SIGABRT {si_addr=0} ---\n'
    result = summarize_signal_trace(trace)
    assert result == {'DensifyPointCloud:SIGSEGV': 1, 'other:SIGABRT': 1}
    assert 'private' not in str(result) and '123456' not in str(result)


def test_recorded_diagnostics_have_individual_run_statistics_and_limits():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parents[1]/'research/odm-raster-repeat-diagnostics-evidence.json').read_text())
    trial = data['trial']; stats = trial['per_run_grid_differences']
    assert trial['attempted'] == trial['completed_reconstructions'] == 4
    assert trial['failures'] == [] and trial['signal_tracing_enabled']
    assert trial['grid_joint_count'] == 704 and len(stats) == 3
    assert [s['count'] for s in stats] == [704, 704, 704]
    assert [s['over_1m_count'] for s in stats] == [19, 0, 8]
    assert [s['over_1m_near_mask_edge_count'] for s in stats] == [0, 0, 0]
    assert max(s['max_abs_m'] for s in stats) == pytest.approx(2.2503366470336914)
    assert trial['heldout_joint_by_category'] == {'center': 2, 'edge': 1}
    assert any('not a native stack trace' in item for item in data['limitations'])
