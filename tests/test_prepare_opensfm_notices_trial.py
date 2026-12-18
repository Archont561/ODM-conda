import hashlib

import pytest

from common import ROOT, ScaffoldError
from prepare_opensfm_notices_trial import NOTICES, prepare_trial, verify_trial_notices


def test_trial_notice_audit_fails_closed():
    prefix = 'share/licenses/opensfm-odm/'
    payload = {prefix + name: (ROOT / 'research/notices' / name).read_bytes() for name in NOTICES}
    verify_trial_notices(payload)
    for name in NOTICES:
        bad = dict(payload)
        del bad[prefix + name]
        with pytest.raises(ScaffoldError, match='notice'):
            verify_trial_notices(bad)
        bad[prefix + name] = b'modified'
        with pytest.raises(ScaffoldError, match='notice'):
            verify_trial_notices(bad)


def test_trial_preparation_checks_input_notices(tmp_path):
    # Missing notices must be rejected before a stage is made.
    with pytest.raises(ScaffoldError, match='notice'):
        prepare_trial(tmp_path / 'stage', root=tmp_path)
    assert not (tmp_path / 'stage').exists()


def test_trial_notices_have_expected_hashes():
    for name, digest in NOTICES.items():
        assert hashlib.sha256((ROOT / 'research/notices' / name).read_bytes()).hexdigest() == digest


def test_trial_stage_has_distinct_identity_and_full_only_notices(tmp_path):
    stage = tmp_path / 'stage'
    prepare_trial(stage)
    recipe = (stage / 'research/recipes/opensfm-odm/recipe.yaml').read_text()
    assert 'research_notices_opencv413_${{ hash }}_5' in recipe
    assert recipe.count('>=4.13,<4.14') == 2
    builder = (stage / 'scripts/build_open_research.py').read_text()
    assert "if name == 'opensfm-odm':\n            copy_notices" in builder
    compile(builder, str(stage / 'scripts/build_open_research.py'), 'exec')


def test_recorded_hosted_candidate_metadata():
    import json
    evidence = json.loads((ROOT / 'research/opensfm-notices-trial-evidence.json').read_text())
    assert evidence['package_sha256'] == '4bd4ee0e8a83bcd369638adaceee45e27cad74cde2c38a60708c2843fe3dccd4'
    assert evidence['build'] == 'research_notices_opencv413_873e7db_5'
    assert evidence['license'] == 'LicenseRef-Unreviewed'
    assert evidence['payload_count'] == 136
    assert evidence['notices'] == NOTICES
    assert 'two_notice_hashes' in evidence['validation']
