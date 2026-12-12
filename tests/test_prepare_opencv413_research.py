from pathlib import Path
import pytest
from common import ScaffoldError
import prepare_opencv413_research as experiment


def test_experiment_copies_only_expected_constraints_and_does_not_mutate_source(tmp_path, monkeypatch):
    root = tmp_path/'repo'; root.mkdir()
    files = []
    for name in experiment.RECIPES:
        file = root/name; file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(('build:\n  number: 2\n' if name == experiment.RECIPES[0] else 'build:\n  number: 0\n  string: research_${{ hash }}_0\n' if name == experiment.RECIPES[1] else '') + 'host: >=4.12,<4.13\nrun: >=4.12,<4.13\n')
        files.append(file)
    monkeypatch.setattr(experiment, 'repository_files', lambda _: files)
    destination = tmp_path/'stage'
    experiment.prepare(destination, root)
    for name in experiment.RECIPES:
        assert (root/name).read_text().count(experiment.OLD) == 2
        text = (destination/name).read_text()
        assert text.startswith(experiment.WARNING) and text.count(experiment.NEW) == 2
    assert 'string: research_${{ hash }}_2' in (destination/experiment.RECIPES[0]).read_text()
    assert 'string: research_opencv413_${{ hash }}_0' in (destination/experiment.RECIPES[1]).read_text()
    assert 'string: research_${{ hash }}_0' in (root/experiment.RECIPES[1]).read_text()
    with pytest.raises(ScaffoldError): experiment.prepare(destination, root)
    with pytest.raises(ScaffoldError): experiment.prepare(root/'inside', root)
    files[0].write_text('changed')
    with pytest.raises(ScaffoldError): experiment.prepare(tmp_path/'invalid', root)
    assert not (tmp_path/'invalid').exists()


def test_hosted_scoped_abi_evidence_has_explicit_identity_and_limits():
    import json
    from common import ROOT
    evidence = json.loads((ROOT/'research/opensfm-opencv413-identity-evidence.json').read_text())
    assert evidence['conclusion'] == 'success'
    assert evidence['package'] == 'opensfm-scoped-odm-0.5.2-research_opencv413_873e7db_0'
    assert evidence['runtime_constraint'] == 'py-opencv >=4.13,<4.14'
    assert len(evidence['package_sha256']) == len(evidence['reduced_source_sha256']) == 64
    assert any('No joint final ODM/OpenMVS solve' in item for item in evidence['limitations'])
