import pytest
from common import ScaffoldError
from run_odm_full_opensfm_copr_trial import OLD_SPEC, NEW_SPEC, change_spec, verify_candidate_index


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
