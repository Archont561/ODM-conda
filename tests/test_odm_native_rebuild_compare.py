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


def test_text_section_extraction_ignores_trailing_nonsection_bytes(tmp_path):
    import shutil
    import subprocess
    from odm_native_rebuild_compare import text_section_sha256

    if not shutil.which('cc') or not shutil.which('objcopy'):
        pytest.skip('native compiler and objcopy required')
    source = tmp_path/'demo.c'
    binary = tmp_path/'demo'
    source.write_text('int main(void) { return 0; }\n')
    subprocess.run(['cc', str(source), '-o', str(binary)], check=True, capture_output=True)
    elf = binary.read_bytes()
    assert text_section_sha256(elf) == text_section_sha256(elf + b'trailing bytes')
    with pytest.raises(ScaffoldError, match='text section'):
        text_section_sha256(b'not an ELF')


def test_recorded_native_rebuild_evidence_keeps_limits_and_differences():
    import json
    from common import ROOT
    report = json.loads((ROOT/'research/odm-native-rebuild-comparison-evidence.json').read_text())
    assert report['conclusion'] == 'success'
    sfm = report['results']['opensfm']['native_comparison']
    mvs = report['results']['openmvs']['native_comparison']
    assert (sfm['identical_count'], sfm['identical_text_section_count'], sfm['file_count']) == (0, 7, 8)
    assert (mvs['identical_count'], mvs['identical_text_section_count'], mvs['file_count']) == (0, 2, 2)
    assert any('not the original build lock' in item for item in report['limitations'])
