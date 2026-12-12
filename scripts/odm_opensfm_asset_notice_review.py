#!/usr/bin/env python3
"""Inspect a few pinned OpenSfM notice and asset bytes, not license clearance."""
from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from common import ScaffoldError, fail_cli, sha256
from opensfm_graph_policy import PRIMARY
from tetraflow_source_receipt import inspect_archive

SOURCE_ROOT = 'OpenSfM-c5328439465e6ace011f39077d1077d7b1cdd65d'
REVIEW_FILES = frozenset({'LICENSE', 'setup.py', 'opensfm/data/sensor_data.readme.txt',
                          'opensfm/data/sensor_data.json', 'opensfm/data/camera_calibration.yaml'})


def review(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Missing or unsafe OpenSfM archive')
    with tempfile.TemporaryDirectory(prefix='odm-opensfm-asset-') as directory:
        snapshot = Path(directory) / 'source.tar.gz'
        with path.open('rb') as source, snapshot.open('xb') as target:
            size = 0
            while block := source.read(1024 * 1024):
                size += len(block)
                if size > 1024 * 1024 * 1024:
                    raise ScaffoldError('Source archive exceeds size limit')
                target.write(block)
        inventory = inspect_archive(snapshot, PRIMARY['sha256'], SOURCE_ROOT)
        selected = {}
        with tarfile.open(snapshot, 'r:gz') as archive:
            for member in archive:
                if not member.isfile():
                    continue
                path_in_archive = PurePosixPath(member.name).relative_to(SOURCE_ROOT).as_posix()
                if path_in_archive not in REVIEW_FILES:
                    continue
                stream = archive.extractfile(member)
                if stream is None:
                    raise ScaffoldError('Cannot read selected source member')
                with stream:
                    data = stream.read()
                if hashlib.sha256(data).hexdigest() != inventory['files'][path_in_archive]['sha256']:
                    raise ScaffoldError('Source member differs from verified snapshot')
                selected[path_in_archive] = data
        if snapshot.is_symlink() or not snapshot.is_file() or sha256(snapshot) != PRIMARY['sha256']:
            raise ScaffoldError('Source snapshot changed during review')
        if set(selected) != REVIEW_FILES:
            raise ScaffoldError('Missing selected OpenSfM source members')
        readme = selected['opensfm/data/sensor_data.readme.txt']
        return {'archive_sha256': PRIMARY['sha256'],
                'files': {name: {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}
                          for name, data in sorted(selected.items())},
                'observations': {
                    'root_license_mentions_affero': b'GNU AFFERO GENERAL PUBLIC LICENSE' in selected['LICENSE'],
                    'setup_declares_bsd': b'license="BSD"' in selected['setup.py'],
                    'sensor_readme_claims_simplified_bsd': b'Simplified BSD license' in readme,
                    'sensor_readme_attributes_initial_database': b'Gregor Brdnik' in readme and b'digicamdb.com' in readme,
                    'setup_lists_sensor_json': b'data/sensor_data.json' in selected['setup.py'],
                    'setup_lists_calibration_yaml': b'data/camera_calibration.yaml' in selected['setup.py'],
                },
                'scope': 'selected literal source observations; not asset provenance, legal conclusion or release approval'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--opensfm', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(review(args.opensfm), sort_keys=True, indent=2))


if __name__ == '__main__':
    fail_cli(main)
