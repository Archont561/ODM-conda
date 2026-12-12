from pathlib import Path


def test_optional_vm_fixture_has_proj_and_disk_backed_scratch():
    root = Path(__file__).resolve().parents[1]
    guide = (root / 'research/odm-dense-vm-testing.md').read_text()
    fixture = guide.index('"$PREFIX/bin/python" -s -E "$REPO/scripts/odm_registration_diagnostics.py"')
    proj = guide.index('export PROJ_DATA="$PREFIX/share/proj" PROJ_LIB="$PREFIX/share/proj"')
    assert proj < fixture
    assert 'export TMPDIR="$WORK/tmp" PIXI_CACHE_DIR="$WORK/pixi-cache"' in guide
    assert 'never forward an authorization header or token' in guide


def test_report_is_identified_as_user_report_not_survey_accuracy():
    root = Path(__file__).resolve().parents[1]
    summary = (root / 'research/odm-dense-vm-report-summary.md').read_text()
    assert 'user-reported observations' in summary
    assert '443 matching package identities' in summary
    assert 'not a validated minimum' in summary
    assert 'does not\nestablish independent surveyed elevations' in summary
