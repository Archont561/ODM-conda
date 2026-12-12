#!/usr/bin/env python3
"""Compare scoped research-package runtime files with a hash-pinned source archive.

This is a byte comparison of a bounded installed subtree, not a reproducible
native build, corresponding-source offer, license review or release approval.
"""
import argparse
import json
import tempfile
from pathlib import Path, PurePosixPath

from audit_open_research import verify_index, verify_scoped_assets
from common import ScaffoldError, fail_cli, sha256
from opensfm_graph_policy import PRIMARY
from package_archive import read_package
from private_odm_bundle import verify
from source_graph import unpack_archive

ROOT_IN_PACKAGE = 'lib/python3.12/site-packages/opensfm/'
GENERATED_OR_MODIFIED = {'dataset.py', 'scoped_runtime_guard.py'}


def compare_payload(payload, source_tree):
    """Classify installed OpenSfM files; upstream-only files are not assessed."""
    source = Path(source_tree)/'opensfm'
    if source.is_symlink() or not source.is_dir():
        raise ScaffoldError('Missing source OpenSfM directory')
    verify_scoped_assets(payload)
    matched = []
    missing = []
    changed = []
    native = []
    generated = []
    for name, content in sorted(payload.items()):
        if not name.startswith(ROOT_IN_PACKAGE):
            continue
        relative = name[len(ROOT_IN_PACKAGE):]
        parts = PurePosixPath(relative).parts
        if not parts or '..' in parts or relative.startswith('/') or '\\' in relative:
            raise ScaffoldError('Unsafe installed OpenSfM path')
        if relative in GENERATED_OR_MODIFIED:
            generated.append(relative)
            continue
        if relative.endswith('.so'):
            native.append(relative)
            continue
        path = source.joinpath(*parts)
        if path.is_symlink():
            raise ScaffoldError('Unsafe source member')
        if not path.is_file():
            missing.append(relative)
        elif path.read_bytes() != content:
            changed.append(relative)
        else:
            matched.append(relative)
    if set(generated) != GENERATED_OR_MODIFIED or not native or not matched:
        raise ScaffoldError('Incomplete scoped OpenSfM runtime')
    return {'matched_count': len(matched), 'source_missing': missing, 'source_different': changed,
            'known_modified_or_generated': generated, 'native_extension_count': len(native),
            'scope': 'Installed OpenSfM subtree only; compiled native extensions and upstream-only files are not compared.'}


def review(bundle, manifest_sha, source_archive):
    bundle, source_archive = Path(bundle), Path(source_archive)
    verify(bundle, expected_manifest_sha=manifest_sha)
    if source_archive.is_symlink() or not source_archive.is_file() or sha256(source_archive) != PRIMARY['sha256']:
        raise ScaffoldError('OpenSfM original source SHA256 mismatch')
    matches = list((bundle/'channel/linux-64').glob('opensfm-scoped-odm-*.conda'))
    if len(matches) != 1:
        raise ScaffoldError('Expected exactly one scoped OpenSfM research package')
    info, payload = read_package(matches[0])
    try:
        index = json.loads(info['info/index.json'])
    except (KeyError, ValueError) as error:
        raise ScaffoldError('Invalid scoped OpenSfM index') from error
    verify_index('opensfm-scoped-odm', index)
    with tempfile.TemporaryDirectory(prefix='opensfm-source-compare-') as temp:
        source = Path(temp)
        unpack_archive(source_archive, source)
        result = compare_payload(payload, source)
    return {'package_name': index['name'], 'package_version': index['version'], 'package_build': index['build'],
            'package_sha256': sha256(matches[0]), 'original_archive_sha256': sha256(source_archive),
            'manifest_sha256': manifest_sha, 'comparison': result,
            'limitations': ['Not proof of compiled binary/source equivalence or reproducible build.',
                            'Not a legal conclusion, source offer, asset-rights review or release approval.',
                            'Only installed OpenSfM subtree is compared; vmem, dependencies, patches and build closure need separate review.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--opensfm-archive', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(review(args.bundle, args.manifest_sha256, args.opensfm_archive), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
