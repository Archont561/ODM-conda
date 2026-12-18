from odm_boruszyn_trace import parse_stage_log


def test_extracts_allowlisted_values_without_paths():
    text = ('Depthmap resolution set to: 320px\n'
            'renderdem "/sensitive/input.laz" --outdir "/sensitive" --output-type max '
            '--radiuses 0.2,0.4 --resolution 0.2 --decimation 1 --classification -1 --max-tiles 23\n')
    result = parse_stage_log(text)
    assert result['depthmap_resolution_px'] == 320
    assert result['renderdem'] == {'radii': [0.2, 0.4], 'resolution': 0.2,
        'decimation': 1.0, 'classification': -1.0, 'max_tiles': 23.0}
    assert 'sensitive' not in str(result)


def test_absent_settings_are_not_invented():
    assert parse_stage_log('') == {'openmvs_oom_fallback': False, 'openmvs_visibility_fallback': False}
