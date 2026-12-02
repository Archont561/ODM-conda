from odm_vertical_repeat_fixture import CONTROLS, HELD_OUT, classify_last_stage, prepare_gcp


def test_center_targets_are_withheld_and_inputs_identical():
    labels = sorted(CONTROLS | HELD_OUT)
    source = '+proj=utm +zone=11\n' + '\n'.join(f'{100+i} {200+i} 0 10 20 a.jpg {label}' for i,label in enumerate(labels))
    first, held = prepare_gcp(source, 0)
    again, repeated = prepare_gcp(source, 0)
    assert first == again and held == repeated and len(held) == 2
    assert all(name not in first for name in HELD_OUT)
    assert all(name in first for name in CONTROLS)


def test_last_stage_and_failure_signatures_do_not_leak_log_text():
    result = classify_last_stage('running opensfm stage\nprivate 123456\nrunning openmvs stage\nSIGSEGV')
    assert result == {'last_recognized_stage': 'openmvs', 'segfault_signature': True, 'oom_signature': False}
    assert '123456' not in str(result)


def test_recorded_repeat_report_preserves_scope_and_crash_limitation():
    import json
    from pathlib import Path
    evidence = json.loads((Path(__file__).resolve().parents[1]/'research/odm-repeat-coverage-evidence.json').read_text())
    trial = evidence['trial']
    assert trial['completed'] and trial['completed_reconstructions'] == 2
    assert trial['heldout_joint_count'] == 2
    assert all(item['valid'] == 2 and item['outside_extent'] == 0 and item['masked'] == 0 for item in trial['coverage'])
    assert trial['grid_joint_count'] == 654
    assert abs(trial['grid_median_repeat_difference_m'] + .28600001335144043) < 1e-9
    assert trial['grid_max_abs_repeat_difference_m'] > 7
    assert evidence['replay']['count'] == 437
    assert any('exit 139' in item for item in evidence['limits'])
