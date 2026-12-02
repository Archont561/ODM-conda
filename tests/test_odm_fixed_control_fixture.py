import pytest
from odm_fixed_control_fixture import CATEGORIES, CONTROLS, HELD_OUT, prepare_gcp, classify_last_stage


def test_control_geometry_fixed_and_four_probes_withheld():
    source = '+proj=utm +zone=11\n' + '\n'.join(
        f'{100+i} {200+i} 0 10 20 a.jpg {name}'
        for i, name in enumerate(sorted(CONTROLS | HELD_OUT)))
    controls, withheld = prepare_gcp(source, 0)
    assert len(CONTROLS) == 4 and len(withheld) == 4
    assert set(CATEGORIES['edge']) | set(CATEGORIES['center']) == HELD_OUT
    assert all(n not in controls for n in HELD_OUT)
    assert all(n in controls for n in CONTROLS)
    assert prepare_gcp(source, 0) == (controls, withheld)
    with pytest.raises(ValueError, match='missing'):
        prepare_gcp(source.replace('gcp02', 'badpoint'), 0)


def test_failure_classifier_redacts_unrecognized_details():
    result = classify_last_stage('running opensfm stage\nsecret coordinates 123456\nsegmentation fault')
    assert result['last_recognized_stage'] == 'opensfm'
    assert result['segfault_signature']
    assert '123456' not in str(result) and 'secret' not in str(result)


def test_recorded_fixed_control_results_and_limitations():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parents[1]/'research/odm-fixed-control-evidence.json').read_text())
    report = data['trial']
    assert report['attempted'] == report['completed_reconstructions'] == 4
    assert report['failures'] == [] and report['byte_identical_image_inputs']
    assert report['heldout_joint_by_category'] == {'center': 2, 'edge': 2}
    assert report['grid_joint_count'] == 726 and report['grid_pooled_difference_count'] == 2178
    assert report['grid_max_abs_pooled_difference_m'] == pytest.approx(5.532456874847412)
    assert data['replay']['count'] == 437 and data['replay']['no_source_overlay']
    assert any('exit 139' in line for line in data['limitations'])
