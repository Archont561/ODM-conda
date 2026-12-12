import pytest

import opensfm_package_source_compare as compare
from common import ScaffoldError


def test_classifies_runtime_matches_differences_and_native_files(tmp_path, monkeypatch):
    source = tmp_path/'opensfm'
    source.mkdir()
    (source/'match.py').write_bytes(b'exact')
    (source/'changed.py').write_bytes(b'original')
    root = compare.ROOT_IN_PACKAGE
    payload = {root+'dataset.py': b'known patched', root+'scoped_runtime_guard.py': b'known guard',
               root+'match.py': b'exact', root+'changed.py': b'different', root+'missing.py': b'file',
               root+'native.cpython-312-x86_64-linux-gnu.so': b'ELF'}
    monkeypatch.setattr(compare, 'verify_scoped_assets', lambda p: None)
    report = compare.compare_payload(payload, tmp_path)
    assert report['matched_count'] == 1
    assert report['source_different'] == ['changed.py'] and report['source_missing'] == ['missing.py']
    assert report['native_extension_count'] == 1
    assert report['known_modified_or_generated'] == ['dataset.py', 'scoped_runtime_guard.py']
    with pytest.raises(ScaffoldError, match='Unsafe installed'):
        compare.compare_payload(payload | {root+'../escape': b'x'}, tmp_path)


def test_refuses_missing_or_symlinked_source(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, 'verify_scoped_assets', lambda p: None)
    with pytest.raises(ScaffoldError, match='Missing source'):
        compare.compare_payload({}, tmp_path)


def test_recorded_source_review_preserves_native_and_legal_limits():
    import json
    from common import ROOT
    data = json.loads((ROOT/'research/odm-opensfm-openmvs-source-review-evidence.json').read_text())
    assert data['conclusion'] == 'success'
    opensfm = data['opensfm_comparison']
    comparison = opensfm['comparison']
    assert comparison['matched_count'] == 102 and comparison['native_extension_count'] == 8
    assert comparison['source_missing'] == comparison['source_different'] == []
    assert opensfm['package_sha256'] == data['opensfm_audit']['package_sha256']
    assert data['openmvs_audit']['research_audit'] == data['opensfm_audit']['research_audit'] == 'passed'
    assert 'not full source correspondence or rights' in data['opensfm_audit']['scope']
    assert any('owner approval remain unresolved' in item for item in data['limitations'])
