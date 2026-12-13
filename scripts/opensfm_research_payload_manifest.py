#!/usr/bin/env python3
"""Produce metadata-only inventory of a distinct full OpenSfM research package.

No payload bytes, source text, dependency URLs or build environment are emitted.
This is not a source offer, license approval, reproducibility check or release.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from audit_open_research import verify_index
from common import ScaffoldError, fail_cli, sha256
from package_archive import read_package, validate_member

PREVIOUS_PACKAGE_SHA256 = 'bac1ea6fda5c1ca92b20b9d616f12e6b48849c23a5c812fda3525cce22b3faa9'
SAFE_PATH = re.compile(r'^[A-Za-z0-9_./+\-]+$')


def member_records(group: dict[str, bytes]) -> list[dict]:
    records = []
    for name, data in sorted(group.items()):
        validate_member(name)
        if not SAFE_PATH.fullmatch(name) or '//' in name:
            raise ScaffoldError('Unsafe manifest member path')
        if not isinstance(data, bytes):
            raise ScaffoldError('Invalid package member bytes')
        kind = 'elf' if data.startswith(b'\x7fELF') else ('sqlite' if data.startswith(b'SQLite format 3\0') else 'other')
        records.append({'path': name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'kind': kind})
    return records


def manifest(index: dict, payload: dict[str, bytes], info: dict[str, bytes], digest: str) -> dict:
    verify_index('opensfm-odm', index)
    if not re.fullmatch(r'research_opencv413_pm1_[A-Za-z0-9]+_5', index.get('build', '')):
        raise ScaffoldError('Not the distinct full OpenSfM pm1 research build')
    if index.get('license') != 'LicenseRef-Unreviewed':
        raise ScaffoldError('Research license warning missing')
    if not any(spec.startswith('py-opencv >=4.13,<4.14') for spec in index['depends']):
        raise ScaffoldError('Unexpected OpenCV runtime specification')
    if not re.fullmatch(r'[0-9a-f]{64}', digest) or digest == PREVIOUS_PACKAGE_SHA256:
        raise ScaffoldError('Invalid or previously recorded package identity')
    if not payload or 'info/index.json' not in info:
        raise ScaffoldError('Incomplete package contents')
    payload_records, info_records = member_records(payload), member_records(info)
    return {'schema_version': 1,
            'scope': 'research metadata only; not rights, source, release or reproducibility clearance',
            'package': {'name': index['name'], 'version': index['version'], 'build': index['build'],
                        'subdir': index['subdir'], 'sha256': digest},
            'payload_count': len(payload_records), 'payload': payload_records,
            'info_count': len(info_records), 'info': info_records}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    args = parser.parse_args()
    info, payload = read_package(args.package)
    try:
        index = json.loads(info['info/index.json'])
    except (KeyError, ValueError) as error:
        raise ScaffoldError('Invalid package index') from error
    print(json.dumps(manifest(index, payload, info, sha256(args.package)), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
