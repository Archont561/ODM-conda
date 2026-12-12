#!/usr/bin/env python3
"""Scan verified OpenSfM Git tree text for notice markers; not license clearance."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath

from common import ScaffoldError, fail_cli
from opensfm_graph_policy import PRIMARY

MARKERS = {
    'agpl': rb'\b(?:AGPL(?:[ -]?(?:3(?:\.0)?|v3))?|GNU Affero General Public License)\b',
    'gpl': rb'\b(?:GPL(?:[ -]?(?:[23](?:\.0)?|v[23]))?|GNU General Public License)\b',
    'bsd': rb'\bBSD(?:[ -]?(?:2|3)[ -]Clause)?\b',
    'mit': rb'\bMIT(?:[ -]license)?\b',
    'mpl': rb'\b(?:MPL(?:[ -]?(?:2(?:\.0)?|v2))?|Mozilla Public License)\b',
    'apache': rb'\bApache(?:[ -]License)?\b',
    'spdx': rb'SPDX-License-Identifier\s*:',
    'copyright': rb'\bcopyright\b',
    'nonprofit': rb'\bnon[ -]?profit\b',
    'noncommercial': rb'\bnon[ -]?commercial\b',
}
PATTERNS = {name: re.compile(value, re.I) for name, value in MARKERS.items()}
MAX_FILE = 128 * 1024 * 1024


def scan(repository: Path) -> dict:
    repository = Path(repository)
    if repository.is_symlink() or not repository.is_dir():
        raise ScaffoldError('Invalid OpenSfM checkout')
    revision = subprocess.check_output(['git', '-C', str(repository), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != PRIMARY['commit']:
        raise ScaffoldError('OpenSfM checkout is not the pinned revision')
    tree = subprocess.check_output(['git', '-C', str(repository), 'ls-tree', '-rz', '--full-tree', revision])
    marker_paths = {name: [] for name in PATTERNS}
    notices, gitlinks, counts = {}, {}, Counter()
    for record in tree.split(b'\0'):
        if not record:
            continue
        metadata, raw_path = record.split(b'\t', 1)
        mode, kind, oid = metadata.decode('ascii').split(' ')
        name = raw_path.decode('utf-8')
        parts = PurePosixPath(name).parts
        if not parts or '..' in parts or name.startswith('/') or '\\' in name:
            raise ScaffoldError('Unsafe Git tree path')
        if mode == '160000' and kind == 'commit':
            gitlinks[name] = oid
            continue
        if mode not in ('100644', '100755') or kind != 'blob':
            raise ScaffoldError('Unsupported Git tree entry')
        file = repository
        for part in parts:
            file = file / part
            if file.is_symlink():
                raise ScaffoldError('Symlink in tracked file path')
        if not file.is_file() or file.stat().st_size > MAX_FILE:
            raise ScaffoldError('Missing or oversized tracked file')
        data = file.read_bytes()
        git_id = hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()
        if git_id != oid:
            raise ScaffoldError(f'Tracked file differs from pinned Git blob: {name}')
        counts['tracked_files'] += 1
        base = parts[-1].lower()
        if any(word in base for word in ('license', 'licence', 'copying', 'copyright', 'notice')):
            notices[name] = hashlib.sha256(data).hexdigest()
        try:
            if b'\0' in data:
                raise ValueError('binary data')
            data.decode('utf-8')
        except (UnicodeDecodeError, ValueError):
            counts['non_utf8_or_nul_files'] += 1
            continue
        counts['utf8_text_files'] += 1
        for marker, pattern in PATTERNS.items():
            if pattern.search(data):
                marker_paths[marker].append(name)
    return {'commit': revision, 'tracked_files': counts['tracked_files'],
            'utf8_text_files': counts['utf8_text_files'],
            'non_utf8_or_nul_files': counts['non_utf8_or_nul_files'],
            'gitlinks_not_scanned': dict(sorted(gitlinks.items())),
            'notice_filename_sha256': dict(sorted(notices.items())),
            'marker_counts': {name: len(paths) for name, paths in marker_paths.items()},
            'marker_paths': {name: sorted(paths) for name, paths in marker_paths.items()},
            'scope': 'heuristic markers in pinned tracked UTF-8 files; not license classification or release clearance'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(scan(args.checkout), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
