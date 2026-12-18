import pytest
from common import ROOT, ScaffoldError
from run_odm_full_opensfm_copr_trial import OLD_SPEC, NEW_SPEC, change_spec, retarget_audit, verify_candidate_index


def test_recipe_substitution_is_exact_and_fails_closed(tmp_path):
    recipe = tmp_path/'recipe.yaml'
    recipe.write_text('requirements:\n' + OLD_SPEC + '\n')
    change_spec(recipe)
    assert NEW_SPEC in recipe.read_text() and OLD_SPEC not in recipe.read_text()
    with pytest.raises(ScaffoldError):
        change_spec(recipe)
    recipe.write_text(OLD_SPEC + '\n' + OLD_SPEC + '\n')
    with pytest.raises(ScaffoldError):
        change_spec(recipe)


def test_index_rejects_wrong_identity():
    with pytest.raises(ScaffoldError):
        verify_candidate_index({'name': 'opensfm-scoped-odm'})


def test_full_candidate_retargets_only_expected_scoped_audit(tmp_path):
    candidate = tmp_path/'candidate.conda'
    audit = str(ROOT/'scripts/audit_open_research.py')
    command = ['python', audit, 'opensfm-scoped-odm', str(candidate)]
    updated, changed = retarget_audit(command, candidate)
    assert changed and updated == ['python', audit, 'opensfm-odm', str(candidate)]
    assert retarget_audit(['python', 'other'], candidate) == (['python', 'other'], False)
    with pytest.raises(ScaffoldError):
        retarget_audit(['python', audit, 'opensfm-scoped-odm', 'other.conda'], candidate)


def test_dense_trial_substitutes_and_audits_full_candidate(tmp_path, monkeypatch):
    import private_odm_bundle as bundle
    import run_odm_dense_full_opensfm_trial as dense
    candidate = tmp_path/'candidate.conda'
    recipe = tmp_path/'recipe.yaml'
    recipe.write_text(OLD_SPEC + '\n')
    audit = str(ROOT/'scripts/audit_open_research.py')
    called = []
    monkeypatch.setattr(dense, 'verify_candidate', lambda path: called.append(('verify', path)))
    monkeypatch.setattr(bundle, 'configure_odm_research_recipe', lambda recipe, **kwargs: None)
    monkeypatch.setattr(bundle, 'run', lambda command, **kwargs: called.append(('run', command)))
    def fake_build_packages(work, **kwargs):
        assert bundle.build_recipe(recipe, 'opensfm-scoped-odm', work) == candidate
        bundle.configure_odm_research_recipe(recipe)
        bundle.run(['python', audit, 'opensfm-scoped-odm', str(candidate)])
        return [candidate]
    monkeypatch.setattr(bundle, 'build_packages', fake_build_packages)
    assert dense.build_with_full_opensfm(tmp_path, candidate, tmp_path/'crate') == [candidate]
    assert NEW_SPEC in recipe.read_text()
    assert ('run', ['python', audit, 'opensfm-odm', str(candidate)]) in called
