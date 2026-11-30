import math
import pytest
from odm_checkpoint_shortlist import parse_survey, gps_positions, shortlist, run_local

SURVEY = '''#Label X Y Z
# Control Points - Used for Structure-from-Motion
A 100 100 3.0
B 150 100 1.0
# Check Points - Not used
C 100 101 0.021
'''


def test_parse_classifies_and_rejects_bad_survey():
    points = parse_survey(SURVEY)
    assert [p['role'] for p in points] == ['control', 'control', 'checkpoint']
    with pytest.raises(ValueError, match='duplicate'):
        parse_survey(SURVEY + 'C 1 2 3\n')
    with pytest.raises(ValueError, match='nonfinite'):
        parse_survey(SURVEY.replace('0.021', 'nan'))
    with pytest.raises(ValueError, match='section'):
        parse_survey('C 1 2 3\n')


def test_gps_parsing_and_deterministic_shortlist():
    records = [{'SourceFile': '/images/z.jpg', 'GPSLongitude': 1, 'GPSLatitude': 2, 'ImageWidth': 20, 'ImageHeight': 10},
               {'SourceFile': '/images/a.jpg', 'GPSLongitude': 3, 'GPSLatitude': 4, 'ImageWidth': 20, 'ImageHeight': 10},
               {'SourceFile': '/images/b.jpg'}]
    images, skipped = gps_positions(records, lambda points: [(100, 100), (100, 100)])
    assert skipped == 1
    report = shortlist(parse_survey(SURVEY), images, 'C', 10, 10)
    assert [p['image'] for p in report['checkpoint']['images']] == ['a.jpg', 'z.jpg']
    assert [p['survey']['label'] for p in report['nearby_controls']] == ['A']
    assert report['checkpoint']['survey']['z'] == 0.021
    with pytest.raises(ValueError, match='checkpoint'):
        shortlist(parse_survey(SURVEY), images, 'A', 10, 10)
    with pytest.raises(ValueError, match='radii'):
        shortlist(parse_survey(SURVEY), images, 'C', math.nan, 10)
    with pytest.raises(ValueError, match='wrong number'):
        gps_positions(records, lambda points: [])
    with pytest.raises(ValueError, match='duplicate image'):
        gps_positions(records + [records[0]], lambda points: [])


def test_local_commands_no_altitude_or_network_and_realistic_output(monkeypatch, tmp_path):
    import json
    import subprocess
    import odm_checkpoint_shortlist as module
    survey = tmp_path / 'survey.txt'; survey.write_text(SURVEY)
    image_dir = tmp_path / 'images'; image_dir.mkdir()
    def fake_run(cmd, **kwargs):
        if cmd[0] == 'exiftool':
            assert '-GPSAltitude' not in cmd
            return subprocess.CompletedProcess(cmd, 0, json.dumps([{
                'SourceFile': str(image_dir / 'a.jpg'), 'GPSLongitude': -82.0, 'GPSLatitude': 27.0,
                'ImageWidth': 200, 'ImageHeight': 100}]), '')
        assert cmd[:5] == ['gdaltransform', '-s_srs', 'EPSG:4326', '-t_srs', 'EPSG:6346']
        assert kwargs['env']['PROJ_NETWORK'] == 'OFF'
        return subprocess.CompletedProcess(cmd, 0, '100 100 0\n', '')
    monkeypatch.setattr(module.subprocess, 'run', fake_run)
    report = run_local(survey, image_dir, 'C', 60, 100)
    assert report['gps_images'] == 1
    assert report['image_altitudes_used'] is False
    assert report['checkpoint']['images'][0]['image'] == 'a.jpg'
