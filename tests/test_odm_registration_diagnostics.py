import pytest
from odm_registration_diagnostics import select_shift


def test_select_shift_uses_fixed_support_and_removes_vertical_bias():
    choices = {(0,0): [2, 3, 4, 5], (1,-1): [5, 5.1, 4.9, 5], (-1,0): [6, 6, 6, 6.1]}
    report = select_shift(choices)
    assert report['sample_count'] == 4 and report['candidate_count'] == 3
    assert report['best_shift_pixels'] == [-1,0]
    assert report['best_shift']['median_abs_centered_m'] == 0
    assert report['zero_shift']['median_bias_m'] == 3.5


def test_reject_missing_or_inconsistent_candidate_support():
    with pytest.raises(ValueError, match='zero shift'):
        select_shift({(1,0): [1]})
    with pytest.raises(ValueError, match='equal and nonempty'):
        select_shift({(0,0): [1,2], (1,0): [1]})
    with pytest.raises(ValueError, match='nonfinite'):
        select_shift({(0,0): [float('nan')]})


def test_recorded_registration_evidence_preserves_pairwise_support_and_limits():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parents[1] / 'research/odm-registration-diagnostics-evidence.json').read_text())
    trial = data['trial']
    assert trial['attempted'] == trial['completed_reconstructions'] == 4
    assert trial['failures'] == [] and trial['grid_joint_count'] == 802
    probes = trial['registration_probes']
    assert [p['sample_count'] for p in probes] == [792, 765, 768]
    assert all(p['candidate_count'] == 25 for p in probes)
    assert [p['best_shift_pixels'] for p in probes] == [[-1, -1], [1, 0], [0, -1]]
    assert all(p['best_shift']['max_abs_centered_m'] > p['zero_shift']['max_abs_centered_m'] for p in probes)
    assert any('same per-pair common support' in item for item in data['limitations'])


def test_spatial_holdout_selects_only_on_train_and_freezes_bias():
    from odm_registration_diagnostics import heldout_shift, spatial_partition
    assert spatial_partition(1, 1) == 'train'
    assert spatial_partition(11, 1) == 'test'
    assert spatial_partition(9, 1) is None and spatial_partition(10, 1) is None
    with pytest.raises(ValueError, match='out of range'):
        spatial_partition(40, 0)
    train = {(0, 0): [0, 0, 2, 2], (1, 0): [5, 5, 5, 5]}
    test = {(0, 0): [1, 1, 1], (1, 0): [8, 8, 8]}
    report = heldout_shift(train, test)
    assert report['selected_shift_pixels'] == [1, 0]
    assert report['test_zero_shift']['median_abs_residual_m'] == 0
    assert report['test_selected_shift']['training_bias_m'] == 5
    assert report['test_selected_shift']['median_abs_residual_m'] == 3
    assert report['test_selected_shift']['over_1m_count'] == 3
    with pytest.raises(ValueError, match='candidate shifts differ'):
        heldout_shift(train, {(0, 0): [0]})
    with pytest.raises(ValueError, match='test support'):
        heldout_shift(train, {(0, 0): [0], (1, 0): []})
