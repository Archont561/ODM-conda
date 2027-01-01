#!/usr/bin/env python3
"""Collect sanitized candidate and supplied Conda prefix metadata, never publish.

Caller-supplied prefixes are not cryptographically bound to the package build.
Package record hashes are metadata assertions, not independently verified bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import tempfile
import re
from pathlib import Path

from audit_open_research import verify_index, verify_payload
from common import ScaffoldError, fail_cli
from package_archive import read_package
from prepare_opensfm_notices_trial import NOTICES, verify_trial_notices

SAFE_ID = re.compile(r'^[A-Za-z0-9_.+\-]{1,200}$')
SAFE_LICENSE = re.compile(r'^[A-Za-z0-9_.+()/: -]{1,200}$')
SENSOR_SQLITE_SHA256 = '45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31'
HEX = re.compile(r'^[a-f0-9]{64}$')


def prefix_inventory(prefix: Path) -> list[dict]:
    meta = prefix/'conda-meta'
    if prefix.is_symlink() or not prefix.is_dir() or meta.is_symlink() or not meta.is_dir():
        raise ScaffoldError('Invalid Conda prefix')
    records = []
    names = set()
    for path in sorted(meta.glob('*.json')):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 8*1024*1024:
            raise ScaffoldError('Unsafe Conda metadata')
        item = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(item, dict):
            raise ScaffoldError('Invalid Conda record')
        for key in ('name', 'version', 'build', 'subdir'):
            if not isinstance(item.get(key), str) or not SAFE_ID.fullmatch(item[key]):
                raise ScaffoldError('Unsafe package identity')
        digest = item.get('sha256')
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ScaffoldError('Missing package SHA256 metadata')
        if item['name'] in names:
            raise ScaffoldError('Duplicate package name in prefix')
        names.add(item['name'])
        license_text = item.get('license')
        if not isinstance(license_text, str) or not SAFE_LICENSE.fullmatch(license_text):
            license_text = None
        records.append({**{k: item[k] for k in ('name', 'version', 'build', 'subdir', 'sha256')}, 'license': license_text})
    if not records:
        raise ScaffoldError('Empty Conda prefix')
    return sorted(records, key=lambda r: r['name'])


def capture(package: Path, build: Path, host: Path, runtime: Path) -> dict:
    if package.is_symlink() or not package.is_file() or package.suffix != '.conda':
        raise ScaffoldError('Invalid candidate package')
    with tempfile.TemporaryDirectory(prefix='opensfm-inventory-') as temp:
        snapshot = Path(temp)/'candidate.conda'
        digest = hashlib.sha256()
        total = 0
        fd = os.open(package, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
        with os.fdopen(fd, 'rb') as incoming, snapshot.open('xb') as outgoing:
            if not stat.S_ISREG(os.fstat(incoming.fileno()).st_mode):
                raise ScaffoldError('Candidate must be a regular file')
            while block := incoming.read(1024*1024):
                total += len(block)
                if total > 1024*1024*1024:
                    raise ScaffoldError('Candidate exceeds snapshot size limit')
                digest.update(block)
                outgoing.write(block)
        info, payload = read_package(snapshot)
    try:
        index = json.loads(info['info/index.json'])
    except (KeyError, ValueError) as error:
        raise ScaffoldError('Invalid package index') from error
    verify_index('opensfm-odm', index)
    if (not isinstance(index.get('build'), str)
            or not re.fullmatch(r'research_notices_opencv413_[a-z0-9]+_5', index['build'])
            or index.get('license') != 'LicenseRef-Unreviewed'):
        raise ScaffoldError('Not the private notice trial identity')
    verify_payload('opensfm-odm', payload)
    verify_trial_notices(payload)
    sensor = payload.get('lib/python3.12/site-packages/opensfm/data/sensor_data.sqlite')
    if sensor is None or hashlib.sha256(sensor).hexdigest() != SENSOR_SQLITE_SHA256:
        raise ScaffoldError('Missing or modified full sensor database')
    if len({build.resolve(), host.resolve(), runtime.resolve()}) != 3:
        raise ScaffoldError('Build, host and runtime prefixes must be distinct')
    environments = {name: prefix_inventory(path) for name, path in
                    (('build', build), ('host', host), ('runtime', runtime))}
    runtime_candidate = [item for item in environments['runtime'] if item['name'] == index['name']]
    if (len(runtime_candidate) != 1 or any(runtime_candidate[0][key] != index[key] for key in ('version', 'build', 'subdir'))
            or runtime_candidate[0]['sha256'] != digest.hexdigest()):
        raise ScaffoldError('Runtime metadata does not match candidate identity and SHA256')
    return {'schema_version': 1,
            'scope': 'private research metadata only; prefixes supplied by caller and not proven to belong to this build; hashes are Conda metadata claims, not verified archive bytes; no RPATH, source completeness, license or release approval',
            'package': {'name': index['name'], 'version': index['version'], 'build': index['build'],
                        'subdir': index['subdir'], 'sha256': digest.hexdigest(), 'license': index['license'],
                        'payload_files': len(payload)},
            'notice_hashes': {name: hashlib.sha256(payload['share/licenses/opensfm-odm/' + name]).hexdigest()
                              for name in NOTICES},
            'environments': environments}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('package', 'build', 'host', 'runtime'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(capture(args.package, args.build, args.host, args.runtime), indent=2, sort_keys=True))


if __name__ == '__main__':
    fail_cli(main)
