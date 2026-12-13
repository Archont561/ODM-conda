import json

import pytest

import build_opensfm_artifact_trial as trial
from common import ROOT, ScaffoldError


def test_build_only_copies_verified_package(tmp_path, monkeypatch):
    destination = tmp_path/'artifact'
    destination.mkdir()
    package = tmp_path/'opensfm-odm-test.conda'
    package.write_bytes(b'candidate')
    events = []
    monkeypatch.setattr(trial, 'prepare_trial', lambda stage: events.append('stage'))
    monkeypatch.setattr(trial, 'build_recipe', lambda *args: package)
    monkeypatch.setattr(trial.subprocess, 'run', lambda *args, **kwargs: events.append('audit'))
    monkeypatch.setattr(trial, 'read_package', lambda _: ({'info/index.json': json.dumps({'build': 'research_notices_opencv413_x_5', 'license': 'LicenseRef-Unreviewed'}).encode()}, {}))
    monkeypatch.setattr(trial, 'verify_trial_notices', lambda payload: events.append('notices'))
    target = trial.build(destination)
    assert events == ['stage', 'audit', 'notices']
    assert target.read_bytes() == b'candidate'
    with pytest.raises(ScaffoldError, match='empty'):
        trial.build(destination)


def test_notice_failure_prevents_copy(tmp_path, monkeypatch):
    destination = tmp_path/'artifact'
    destination.mkdir()
    package = tmp_path/'trial.conda'
    package.write_bytes(b'candidate')
    monkeypatch.setattr(trial, 'prepare_trial', lambda stage: None)
    monkeypatch.setattr(trial, 'build_recipe', lambda *args: package)
    monkeypatch.setattr(trial.subprocess, 'run', lambda *args, **kwargs: None)
    monkeypatch.setattr(trial, 'read_package', lambda _: ({'info/index.json': json.dumps({'build': 'research_notices_opencv413_x_5', 'license': 'LicenseRef-Unreviewed'}).encode()}, {}))
    def fail(_):
        raise ScaffoldError('notice failed')
    monkeypatch.setattr(trial, 'verify_trial_notices', fail)
    with pytest.raises(ScaffoldError, match='notice failed'):
        trial.build(destination)
    assert not list(destination.iterdir())


def test_workflow_artifact_only_and_separate_retest():
    text = (ROOT/'.github/workflows/opensfm-artifact-trial.yml').read_text()
    assert 'needs: build' in text
    assert 'path: ${{ runner.temp }}/opensfm-research-artifact/*.conda' in text
    assert 'retention-days: 3' in text
    assert 'needs.build.outputs.sha256' in text
    assert 'scripts/build_opensfm_artifact_trial.py test' in text
    assert 'upload prefix' not in text


def test_downloaded_checks_hash_and_runs_audit_and_retest(tmp_path, monkeypatch):
    package = tmp_path/'test.conda'
    package.write_bytes(b'candidate')
    commands = []
    monkeypatch.setattr(trial, 'run', lambda args: commands.append(args))
    monkeypatch.setattr(trial, 'rattler', lambda: 'rattler-build')
    monkeypatch.setattr(trial, 'read_package', lambda _: ({}, {}))
    monkeypatch.setattr(trial, 'verify_trial_notices', lambda _: None)
    with pytest.raises(ScaffoldError, match='checksum'):
        trial.test_downloaded(tmp_path, 'a'*64)
    assert not commands
    trial.test_downloaded(tmp_path, trial.sha256(package))
    assert len(commands) == 2
    assert commands[0][2] == 'opensfm-odm'
    assert commands[1][1] == 'test'
