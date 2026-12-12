#!/usr/bin/env python3
"""Heuristic, hash-pinned archive header triage, not license clearance."""
from __future__ import annotations

import argparse
import json
import re
import tarfile
import tempfile
from collections import Counter
from pathlib import Path, PurePosixPath

from common import ScaffoldError, fail_cli, sha256
from tetraflow_source_receipt import ARCHIVES, inspect_archive

PATTERNS = {
    'agpl': re.compile(rb'\b(?:a[g ]pl|affero general public license)\b', re.I),
    'gpl': re.compile(rb'\b(?:gpl|gnu general public license)\b', re.I),
    'lgpl': re.compile(rb'\b(?:lgpl|lesser general public license)\b', re.I),
    'mpl': re.compile(rb'\b(?:mpl(?:[ -]2[.]0)?|mozilla public license)\b', re.I),
    'boost': re.compile(rb'\bboost software license\b', re.I),
    'noncommercial': re.compile(rb'\b(?:non[ -]?commercial|not for commercial)\b', re.I),
    'academic': re.compile(rb'\b(?:academic (?:use|research)|research (?:use|only))\b', re.I),
    'nonprofit': re.compile(rb'\bnon[ -]?profit\b', re.I),
    'reserved_rights': re.compile(rb'\b(?:proprietary|all rights reserved)\b', re.I),
    'spdx': re.compile(rb'\bSPDX-License-Identifier\s*:', re.I),
    'copyright': re.compile(rb'\bcopyright\b', re.I),
}
SUFFIXES = frozenset({'.c', '.cc', '.cpp', '.cxx', '.h', '.hpp', '.hxx', '.inl', '.cu', '.cuh'})
HEADER_BYTES = 8192


def scan(path: Path, archive_name: str) -> dict:
    """Scan a private, verified snapshot rather than reopening the caller's path."""
    expected, root = ARCHIVES[archive_name]
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Missing or unsafe source archive')
    with tempfile.TemporaryDirectory(prefix='odm-notice-scan-') as temporary:
        snapshot = Path(temporary) / 'archive.tar.gz'
        with path.open('rb') as source, snapshot.open('xb') as target:
            # Bounded copy avoids filling temporary storage with an arbitrary input.
            total = 0
            while block := source.read(1024 * 1024):
                total += len(block)
                if total > 1024 * 1024 * 1024:
                    raise ScaffoldError('Source archive exceeds size limit')
                target.write(block)
        inventory = inspect_archive(snapshot, expected, root)
        result = scan_snapshot(snapshot, root, expected, inventory)
        if snapshot.is_symlink() or not snapshot.is_file() or sha256(snapshot) != expected:
            raise ScaffoldError('Source snapshot changed during scan')
        return result


def scan_snapshot(path: Path, root: str, expected: str, inventory: dict) -> dict:
    categories = Counter()
    flagged = {}
    files_scanned = 0
    with tarfile.open(path, 'r:gz') as archive:
        for member in archive:
            if not member.isfile() or PurePosixPath(member.name).suffix.lower() not in SUFFIXES:
                continue
            stream = archive.extractfile(member)
            if stream is None:
                raise ValueError('Cannot read validated member')
            with stream:
                header = stream.read(HEADER_BYTES)
            markers = [name for name, pattern in PATTERNS.items() if pattern.search(header)]
            relative = str(PurePosixPath(member.name).relative_to(root))
            files_scanned += 1
            categories.update(markers)
            if any(name in markers for name in ('noncommercial', 'academic', 'nonprofit', 'reserved_rights')):
                flagged[relative] = markers
    return {'archive_sha256': expected, 'regular_files': inventory['file_count'],
            'source_headers_scanned': files_scanned, 'first_bytes': HEADER_BYTES,
            'marker_counts': {name: categories[name] for name in PATTERNS},
            'review_flag_paths': dict(sorted(flagged.items())),
            'notice_path_candidates': inventory['notice_name_candidates']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--openmvs', type=Path, required=True)
    parser.add_argument('--eigen', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps({'scope': 'bounded heuristic; not a license classification or release approval',
                      'openmvs': scan(args.openmvs, 'openmvs.tar.gz'),
                      'eigen': scan(args.eigen, 'eigen.tar.gz')}, sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
