import json
from pathlib import Path

import pytest

import odm_dem_trace_notices as notices


def trace():
    return {'stage': 'after_crop', 'scope': 'dsm', 'summary': {'dimensions': [2,2],
            'valid': 4, 'masked': 0, 'nonfinite': 0, 'minimum': 7., 'maximum': 7.,
            'constant': True, 'scan_skipped': False}}


def baseline():
    return {'case':'repeat_1', 'returncode':0, 'validation':'failed', 'reason':'dsm_constant',
            'last_stage':'odm_dem', 'cloud_counts':{'input':16,'filtered':16,'georeferenced':16},
            'dsm':{'dimensions':[2,2],'minimum':7.,'maximum':7.,'valid_pixels':None,'masked_pixels':None},
            'trace':[trace()]}


def test_spool_atomic_and_safe(monkeypatch, tmp_path):
    monkeypatch.setenv('RUNNER_TEMP', str(tmp_path))
    spool = notices.safe_dir(str(tmp_path/'reports'))
    notices.save(spool, 'repeat_1', baseline())
    assert notices.baseline_payload(notices.read(spool, 'repeat_1'), 'repeat_1')['reason'] == 'dsm_constant'
    assert notices.read(spool, 'repeat_2') is None
    with pytest.raises(ValueError):
        notices.safe_dir(str(tmp_path))
    with pytest.raises(ValueError):
        notices.save(spool, '../secret', {})
    (spool/'repeat_2.json').symlink_to(spool/'repeat_1.json')
    with pytest.raises(ValueError):
        notices.read(spool, 'repeat_2')


def test_reporter_rejects_raw_path_and_extra_fields():
    data = baseline(); data['trace'][0]['path'] = '/private/cloud'
    with pytest.raises(ValueError):
        notices.baseline_payload(data, 'repeat_1')
    with pytest.raises(ValueError):
        notices.status_payload({'phase':'repeat_1_baseline_pipeline','reason':'/private/error'})
    with pytest.raises(ValueError):
        notices.emit('safe', {'data':'x'*4000})


def test_spacing_report_is_split_and_validated():
    metrics = {'runs':2, 'spacing_frequencies':{'0.04':2}, 'modal_bin_frequencies':{'1':2},
               'unique_sample_sequences':1,'unique_sample_multisets':1,'unique_output_bytes':1,'output_point_counts':[64]}
    variants = {v:{t:metrics.copy() for t in ('1','2','4')} for v in notices.VARIANTS}
    case = {'input_points':64,'repeats_per_configuration':2,'variants':variants,
            'all_diagnostic_ply_bytes_equal':True,'fixed_tiebreak_same_spacing_all_threads':True,
            'fixed_tiebreak_same_sample_sequence_all_threads':True}
    data = {'case':'repeat_1','report':{'cases':{'64':case}}}
    rows = notices.spacing_payload(data,'repeat_1','64')
    assert len(rows) == 5
    assert all(len(json.dumps(row).encode()) < 3000 for row in rows)
    assert notices.spacing_payload(data,'repeat_1','full') == []
    variants[notices.VARIANTS[0]]['1']['spacing_frequencies'] = {'/private':1}
    with pytest.raises(ValueError):
        notices.spacing_payload(data,'repeat_1','64')


def test_classification_never_exports_raw_errors():
    assert notices.classify_validation(1, 'private path: DSM is constant; no elevation variation') == 'dsm_constant'
    assert notices.classify_validation(1, '/private/unknown') == 'dsm_validation_failed'
    assert notices.classify_validation(0, '') == 'none'


def test_identity_rejects_non_digest_text():
    identity = {k:'a'*64 for k in ('opensfm_sha256','fpcfilter_sha256','openmvs_sha256','odm_sha256','lock_sha256')}
    identity['private_dem_overlay'] = True
    assert notices.identity_payload(identity) == identity
    identity['fpcfilter_sha256'] = '/private/path'
    with pytest.raises(ValueError):
        notices.identity_payload(identity)


def test_reporting_steps_survive_failure_without_ignoring_study_failure():
    text = (Path(__file__).resolve().parents[1]/'.github/workflows/odm-dem-trace-v2.yml').read_text()
    assert 'continue-on-error' not in text
    assert text.count('if: ${{ always() }}') == 9
    assert text.count('scripts/odm_dem_trace_notices.py') == 9
    assert 'scripts/run_odm_dem_trace_v2.py' in text
    assert 'upload-artifact' not in text


def test_separate_reporter_steps_emit_after_failed_study(monkeypatch, tmp_path):
    import os
    import subprocess
    import sys
    monkeypatch.setenv('RUNNER_TEMP', str(tmp_path))
    spool = notices.safe_dir(str(tmp_path/'reports'))
    notices.save(spool, 'status', {'phase':'repeat_1_baseline_pipeline','reason':'dsm_constant'})
    report = baseline()
    report['trace'] = [dict(trace(), scope='mesh_dsm'), trace()]
    notices.save(spool, 'repeat_1', report)
    env = os.environ.copy(); env['ODM_DEM_TRACE_SPOOL'] = str(spool)
    script = str(Path(__file__).resolve().parents[1]/'scripts/odm_dem_trace_notices.py')
    status = subprocess.run([sys.executable,script,'status','study'], env=env, text=True, capture_output=True, check=True)
    case = subprocess.run([sys.executable,script,'baseline','repeat_1'], env=env, text=True, capture_output=True, check=True)
    missing = subprocess.run([sys.executable,script,'baseline','repeat_2'], env=env, text=True, capture_output=True, check=True)
    assert 'dsm_constant' in status.stdout
    assert 'mesh_dsm' in case.stdout and '"dsm"' in case.stdout
    assert 1 <= case.stdout.count('::notice ') <= 5
    assert str(tmp_path) not in status.stdout + case.stdout
    assert not missing.stdout
