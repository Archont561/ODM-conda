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
