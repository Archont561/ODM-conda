#!/usr/bin/env python3
"""Compare native payload bytes of two private research packages.

Package byte equality and build labels do not establish source correspondence,
reproducibility across environments, source rights or release approval.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from common import ScaffoldError, fail_cli, sha256
from package_archive import read_package
from private_odm_bundle import verify

NAMES = {'opensfm': 'opensfm-scoped-odm', 'openmvs': 'openmvs-dense-research'}


def native_files(payload, kind):
    if kind == 'opensfm':
        pattern = re.compile(r'lib/python3\.12/site-packages/opensfm/(?:pygeo|pygeometry|pyrobust|pybundle|pyfeatures|pydense|pysfm|pymap)\.[^/]+\.so')
        files = {name: data for name, data in payload.items() if pattern.fullmatch(name)}
        expected = 8
        modules = {Path(name).name.split('.', 1)[0] for name in files}
        if modules != {'pygeo', 'pygeometry', 'pyrobust', 'pybundle', 'pyfeatures', 'pydense', 'pysfm', 'pymap'}:
            raise ScaffoldError('Missing or duplicated OpenSfM native module')
    elif kind == 'openmvs':
        names = ('bin/DensifyPointCloud', 'bin/ReconstructMesh')
        files = {name: payload[name] for name in names if name in payload}
        expected = 2
    else:
        raise ScaffoldError('Unknown native component')
    if len(files) != expected or any(not data.startswith(b'\x7fELF') for data in files.values()):
        raise ScaffoldError('Missing, ambiguous or non-ELF native payload')
    return files



def text_section_sha256(elf):
    """Hash the ELF .text section only; not a full program-equivalence test."""
    objcopy = shutil.which('objcopy')
    if not objcopy:
        raise ScaffoldError('objcopy is required for native section comparison')
    with tempfile.TemporaryDirectory(prefix='native-text-compare-') as temporary:
        binary, section = Path(temporary)/'input', Path(temporary)/'section'
        binary.write_bytes(elf)
        result = subprocess.run([objcopy, '--dump-section', f'.text={section}', str(binary)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if result.returncode or not section.is_file() or not section.stat().st_size:
            raise ScaffoldError('Failed to extract a nonempty ELF text section')
        return sha256(section)


def compare_payloads(original, rebuilt, kind):
    first, second = native_files(original, kind), native_files(rebuilt, kind)
    if set(first) != set(second):
        raise ScaffoldError('Native file paths differ; comparisons are not like-for-like')
    def digest(data):
        return hashlib.sha256(data).hexdigest()
    files = [{'path': name, 'original_sha256': digest(first[name]), 'rebuilt_sha256': digest(second[name]),
              'identical': first[name] == second[name],
              'original_text_sha256': text_section_sha256(first[name]),
              'rebuilt_text_sha256': text_section_sha256(second[name])} for name in sorted(first)]
    return {'file_count': len(files), 'identical_count': sum(item['identical'] for item in files),
            'identical_text_section_count': sum(item['original_text_sha256'] == item['rebuilt_text_sha256'] for item in files),
            'files': files}


def compare_packages(original, rebuilt, kind):
    if kind not in NAMES:
        raise ScaffoldError('Unknown native component')
    original, rebuilt = Path(original), Path(rebuilt)
    if any(p.is_symlink() or not p.is_file() for p in (original, rebuilt)):
        raise ScaffoldError('Missing or unsafe candidate package')
    first_info, first_payload = read_package(original)
    second_info, second_payload = read_package(rebuilt)
    try:
        first_index = json.loads(first_info['info/index.json'])
        second_index = json.loads(second_info['info/index.json'])
    except (KeyError, ValueError) as error:
        raise ScaffoldError('Invalid package index') from error
    keys = ('name', 'version', 'build', 'subdir')
    if (first_index.get('name') != NAMES[kind] or
            any(first_index.get(k) != second_index.get(k) for k in keys) or
            first_index.get('subdir') != 'linux-64'):
        raise ScaffoldError('Candidate identities do not match')
    first_deps, second_deps = first_index.get('depends'), second_index.get('depends')
    if not all(isinstance(deps, list) and all(isinstance(v, str) for v in deps) for deps in (first_deps, second_deps)):
        raise ScaffoldError('Invalid runtime dependency declarations')
    return {'kind': kind, 'name': first_index['name'], 'version': first_index['version'], 'build': first_index['build'],
            'original_package_sha256': sha256(original), 'rebuilt_package_sha256': sha256(rebuilt),
            'runtime_dependency_specs_equal': sorted(first_deps) == sorted(second_deps),
            'native_comparison': compare_payloads(first_payload, second_payload, kind),
            'scope': 'Fresh research rebuild with new solver state; runtime specs are not a build/host lock. Byte equality is not source or rights clearance.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--kind', choices=sorted(NAMES), required=True)
    parser.add_argument('--rebuilt', required=True, type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-f0-9]{64}', args.manifest_sha256):
        raise ScaffoldError('Independent manifest SHA256 required')
    verify(args.bundle, expected_manifest_sha=args.manifest_sha256)
    original = list((args.bundle/'channel/linux-64').glob(NAMES[args.kind]+'-*.conda'))
    if len(original) != 1:
        raise ScaffoldError('Expected exactly one anchored package')
    print(json.dumps(compare_packages(original[0], args.rebuilt, args.kind), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
