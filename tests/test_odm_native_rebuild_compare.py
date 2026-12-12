import pytest

from common import ScaffoldError
from odm_native_rebuild_compare import compare_payloads


def test_openmvs_comparison_reports_differences_not_failures(monkeypatch):
    monkeypatch.setattr('odm_native_rebuild_compare.text_section_sha256', lambda x: x.hex())
    original = {'bin/DensifyPointCloud': b'\x7fELF one', 'bin/ReconstructMesh': b'\x7fELF two'}
    rebuilt = original | {'bin/ReconstructMesh': b'\x7fELF changed'}
    report = compare_payloads(original, rebuilt, 'openmvs')
    assert report['file_count'] == 2 and report['identical_count'] == 1
    assert report['identical_text_section_count'] == 1
    assert [item['identical'] for item in report['files']] == [True, False]
    with pytest.raises(ScaffoldError, match='non-ELF'):
        compare_payloads(original, rebuilt | {'bin/ReconstructMesh': b'bad'}, 'openmvs')


def test_opensfm_requires_eight_distinct_matching_extension_paths(monkeypatch):
    monkeypatch.setattr('odm_native_rebuild_compare.text_section_sha256', lambda x: x.hex())
    names = ('pygeo', 'pygeometry', 'pyrobust', 'pybundle', 'pyfeatures', 'pydense', 'pysfm', 'pymap')
    root = 'lib/python3.12/site-packages/opensfm/'
    original = {root + name + '.cpython-312-linux-gnu.so': b'\x7fELF '+name.encode() for name in names}
    assert compare_payloads(original, original, 'opensfm')['identical_count'] == 8
    rebuilt = dict(original)
    rebuilt[root + 'pymap.other.so'] = rebuilt.pop(root + 'pymap.cpython-312-linux-gnu.so')
    with pytest.raises(ScaffoldError, match='paths differ'):
        compare_payloads(original, rebuilt, 'opensfm')
    rebuilt = dict(original)
    rebuilt.pop(root + 'pymap.cpython-312-linux-gnu.so')
    rebuilt[root + 'pygeo.other.so'] = b'\x7fELF other'
    with pytest.raises(ScaffoldError, match='Missing or duplicated'):
        compare_payloads(original, rebuilt, 'opensfm')
