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
