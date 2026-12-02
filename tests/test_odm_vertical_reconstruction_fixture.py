import math
import pytest
from odm_vertical_reconstruction_fixture import CONTROLS, HELD_OUT, compare_samples, prepare_gcp


def source():
    rows = ['+proj=utm +zone=11 +datum=WGS84']
    for i, label in enumerate(sorted(CONTROLS | HELD_OUT)):
        for name in ('a.jpg', 'b.jpg', 'c.jpg'):
            rows.append(f'{100+i} {200+i} 0 10 20 {name} {label}')
    return '\n'.join(rows)


def test_withheld_points_never_written_and_shift_applies_only_to_controls():
    output, positions = prepare_gcp(source(), 10)
    assert len(positions) == 2
    assert all(label not in output for label in HELD_OUT)
    assert len(output.splitlines()) == 19
    assert all(float(line.split()[2]) == 10 for line in output.splitlines()[1:])
    with pytest.raises(ValueError, match='zero-valued source heights'):
        prepare_gcp(source().replace(' 0 10 20 ', ' 1 10 20 '), 0)


def test_compare_excludes_invalid_and_reports_not_assumes_sensitivity():
    result = compare_samples([1, 2, None], [11, 12.1, 3], [1.02, 1.98, 4], 10)
    assert result['joint_sample_count'] == 2
    assert result['gcp_shift_median_m'] == pytest.approx(10.05)
    assert result['camera_altitude_max_abs_dsm_change_m'] == pytest.approx(.02)
    with pytest.raises(ValueError, match='insufficient'):
        compare_samples([1, math.nan], [11, 12], [1, 2], 10)


def test_safe_log_classification_does_not_expose_raw_data():
    from odm_vertical_reconstruction_fixture import classify_log
    result = classify_log('OpenSfM error 12345 secret-point no valid reconstruction', 'baseline', 1)
    assert result['signals']['opensfm'] and result['signals']['missing_reconstruction']
    assert 'secret-point' not in str(result) and '12345' not in str(result)


def test_config_accepts_yaml_booleans_before_and_after_serialization():
    from odm_vertical_reconstruction_fixture import check_config
    assert check_config('bundle_use_gcp: yes\nbundle_use_gps: no\nuse_altitude_tag: yes\n')
    assert check_config('bundle_use_gcp: true\nbundle_use_gps: false\nuse_altitude_tag: true\n')
    with pytest.raises(ValueError, match='configuration'):
        check_config('bundle_use_gcp: true\nbundle_use_gps: true\nuse_altitude_tag: true\n')


def test_missing_withheld_samples_are_reported_without_inventing_values():
    result = compare_samples([None, None], [2, None], [3, None], 10, minimum=0)
    assert result['joint_sample_count'] == 0
    assert result['gcp_shift_median_m'] is None
    assert result['camera_altitude_max_abs_dsm_change_m'] is None
    with pytest.raises(ValueError, match='insufficient'):
        compare_samples([None, None], [2, None], [3, None], 10)


def test_recorded_reconstruction_does_not_claim_checkpoint_or_repeat_validation():
    import json
    from pathlib import Path
    evidence = json.loads((Path(__file__).resolve().parents[1] / 'research/odm-vertical-reconstruction-evidence.json').read_text())
    trial = evidence['trial']; sample = trial['shared_grid_samples']
    assert trial['reconstructions'] == 3 and trial['images_per_reconstruction'] == 41
    assert trial['installed_research_launcher'] and trial['gcp_source_heights_all_zero']
    assert trial['withheld_valid_counts'] == [0, 1, 0]
    assert trial['withheld_target_samples']['joint_sample_count'] == 0
    assert trial['withheld_target_samples']['gcp_shift_median_m'] is None
    assert sample['joint_sample_count'] == 545
    assert sample['gcp_shift_median_m'] == pytest.approx(8.542520523071289)
    assert sample['camera_altitude_median_dsm_change_m'] == pytest.approx(-1.2539790868759155)
    assert evidence['replay']['count'] == 437 and evidence['replay']['no_source_overlay']
    assert evidence['repeated_baseline_attempt']['exit_status'] == 139
    assert not evidence['repeated_baseline_attempt']['repeatability_result_available']
