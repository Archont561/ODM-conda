#!/usr/bin/env python3
"""Inventory the pinned OpenMVS SiftGPU subtree; not a license decision."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from common import ScaffoldError, fail_cli, sha256
from tetraflow_source_receipt import ARCHIVES, inspect_archive

PREFIX = 'ports/siftgpu/'
EDUCATIONAL_GRANT = re.compile(rb'educational,\s*research\s+and\s+non-profit\s+purposes', re.I)
MAX_ARCHIVE_BYTES = 1024 * 1024 * 1024


def review(path: Path) -> dict:
    expected, root = ARCHIVES['openmvs.tar.gz']
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Missing or unsafe source archive')
    with tempfile.TemporaryDirectory(prefix='odm-siftgpu-review-') as directory:
        snapshot = Path(directory) / 'input.tar.gz'
        with path.open('rb') as source, snapshot.open('xb') as target:
            count = 0
            while block := source.read(1024 * 1024):
                count += len(block)
                if count > MAX_ARCHIVE_BYTES:
                    raise ScaffoldError('Source archive exceeds size limit')
                target.write(block)
        inventory = inspect_archive(snapshot, expected, root)
        records = {}
        with tarfile.open(snapshot, 'r:gz') as archive:
            for member in archive:
                if not member.isfile():
                    continue
                relative = PurePosixPath(member.name).relative_to(root).as_posix()
                if not relative.startswith(PREFIX):
                    continue
                stream = archive.extractfile(member)
                if stream is None:
                    raise ScaffoldError('Cannot read subtree member')
                with stream:
                    data = stream.read()
                digest = hashlib.sha256(data).hexdigest()
                if digest != inventory['files'][relative]['sha256']:
                    raise ScaffoldError('Subtree member differs from verified snapshot')
                blob = hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()
                records[relative] = {'sha256': digest, 'git_blob_sha1': blob, 'size': len(data),
                                     'grant_phrase_match': bool(EDUCATIONAL_GRANT.search(data))}
                if relative == PREFIX + 'vcpkg.json':
                    metadata = json.loads(data)
        if snapshot.is_symlink() or not snapshot.is_file() or sha256(snapshot) != expected:
            raise ScaffoldError('Source snapshot changed during review')
        license_path = PREFIX + 'source/LICENSE'
        metadata_path = PREFIX + 'vcpkg.json'
        if license_path not in records or metadata_path not in records or not isinstance(metadata, dict):
            raise ScaffoldError('Missing expected SiftGPU files')
        return {'archive_sha256': expected, 'subtree_file_count': len(records),
                'grant_phrase_file_count': sum(x['grant_phrase_match'] for x in records.values()),
                'vcpkg_declared_license': metadata.get('license'), 'files': dict(sorted(records.items())),
                'scope': 'literal text inventory; no legal or build correspondence conclusion'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--openmvs', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(review(args.openmvs), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
