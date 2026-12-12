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


def test_registration_probe_excludes_masked_pixels_for_all_candidate_shifts():
    from odm_registration_diagnostics import registration_probe, spatial_partition

    class Cell:
        def __init__(self, value):
            self.value = value

        def __getitem__(self, index):
            assert index == (0, 0)
            return self.value

    class Band:
        def __init__(self, masked=False, is_mask=False):
            self.masked = masked
            self.is_mask = is_mask

        def GetMaskBand(self):
            return Band(self.masked, True)

        def ReadAsArray(self, x, y, width, height):
            assert width == height == 1
            if self.is_mask:
                return Cell(not (self.masked and (x, y) == (20, 20)))
            return Cell((x * x + 3 * y * y + x * y) / 100.0)

    class Raster:
        RasterXSize = RasterYSize = 40

        def __init__(self, masked=False):
            self.band = Band(masked)

        def GetRasterBand(self, number):
            assert number == 1
            return self.band

        def GetGeoTransform(self):
            return (0, .2, 0, 0, 0, -.2)

    class Gdal:
        @staticmethod
        def InvGeoTransform(transform):
            return (0, 5, 0, 0, 0, -5)

        @staticmethod
        def ApplyGeoTransform(t, x, y):
            return t[0] + t[1] * x + t[2] * y, t[3] + t[4] * x + t[5] * y

    report = registration_probe(Raster(), Raster(masked=True), Gdal())
    points = [(x, y) for y in range(2, 38) for x in range(2, 38)
              if not (18 <= x <= 22 and 18 <= y <= 22)]
    assert report['sample_count'] == len(points) == 1271
    holdout = report['spatial_holdout']
    assert holdout['train_count'] == sum(spatial_partition(x, y) == 'train' for x, y in points)
    assert holdout['test_count'] == sum(spatial_partition(x, y) == 'test' for x, y in points)
    assert holdout['selected_shift_pixels'] == [0, 0]
    assert holdout['test_selected_shift']['max_abs_residual_m'] == 0


def test_recorded_holdout_evidence_does_not_invent_truncated_pair():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parents[1] / 'research/odm-spatial-holdout-registration-evidence.json').read_text())
    assert data['attempted'] == data['completed_reconstructions'] == 4
    assert data['grid_joint_count'] == 793 and data['incomplete_pair_count'] == 1
    pairs = data['per_pair_holdout_complete']
    assert [(p['train_count'], p['test_count']) for p in pairs] == [(278, 238), (271, 232)]
    assert all(p['selected_shift_pixels'] == [0, 0] for p in pairs)
    assert all(p['test_selected_shift'] == p['test_zero_shift'] for p in pairs)
    assert 'truncated' in data['limitation']


def test_main_emits_separate_sanitized_pair_lines(monkeypatch, capsys, tmp_path):
    import json
    import sys
    import odm_registration_diagnostics as fixture

    result = {'registration_probes': [{'spatial_holdout': {'test_count': 2}},
                                      {'spatial_holdout': {'test_count': 3}}]}
    monkeypatch.setattr(fixture, 'run', lambda prefix, dataset, root, repeats: result)
    monkeypatch.setattr(sys, 'argv', ['fixture', '--prefix', str(tmp_path),
                                      '--dataset', str(tmp_path), '--work', str(tmp_path)])
    fixture.main()
    lines = capsys.readouterr().out.splitlines()
    pair_lines = [line for line in lines if line.startswith('SAFE_REGISTRATION_PAIR ')]
    assert [json.loads(line.split(' ', 1)[1])['repeat_index'] for line in pair_lines] == [1, 2]
    assert all(len(line) < 4096 for line in pair_lines)
    assert lines[-1].startswith('REGISTRATION_DIAGNOSTIC_REPORT ')


def test_repeat_count_is_bounded_before_any_raster_dependency():
    from odm_registration_diagnostics import run
    for value in (0, 5, True, '1'):
        with pytest.raises(ValueError, match='repeats'):
            run(None, None, None, repeats=value)
