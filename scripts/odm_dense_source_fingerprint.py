#!/usr/bin/env python3
"""Fingerprint the pinned dense OpenMVS alternative inputs, not the historical graph."""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from common import ScaffoldError, fail_cli, sha256
from openmvs_graph_policy import fingerprint_tree
from source_graph import unpack_archive

OPENMVS_SHA256 = '4701b4490c8036bc548f23b949d871bd2c133386051aad051d1f3de912b26014'
EIGEN_SHA256 = 'a14492af4d1451a686caadbfd5047ca1216b8c66e71f0e8385afc4bb3ecdc7a3'
DENSE_INPUT_TREE = (2269, '8226c1ae5d9231d0742bf44f01c50553804227439a47d75ed18e158b4f3a88e3')


def fingerprint_inputs(openmvs: Path, eigen: Path) -> tuple[int, str]:
    """Check archives, then fingerprint their combined pre-patch file names/bytes."""
    for path, expected in ((openmvs, OPENMVS_SHA256), (eigen, EIGEN_SHA256)):
        if path.is_symlink() or not path.is_file() or sha256(path) != expected:
            raise ScaffoldError('Invalid or mismatched dense source archive')
    with tempfile.TemporaryDirectory(prefix='odm-dense-source-') as tmp:
        tree = Path(tmp) / 'source'
        tree.mkdir()
        unpack_archive(openmvs, tree)
        target = tree / '_external/eigen'
        if target.is_symlink() or (target.exists() and not target.is_dir()):
            raise ScaffoldError('Unsafe Eigen source target')
        target.mkdir(parents=True, exist_ok=True)
        unpack_archive(eigen, target)
        result = fingerprint_tree(tree)
        if result != DENSE_INPUT_TREE:
            raise ScaffoldError('Unexpected dense source input tree')
        return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--openmvs', type=Path, required=True)
    parser.add_argument('--eigen', type=Path, required=True)
    args = parser.parse_args()
    count, digest = fingerprint_inputs(args.openmvs, args.eigen)
    print(json.dumps({'file_count': count, 'tree_sha256': digest,
                      'scope': 'pre-patch names and bytes; research only'}, sort_keys=True))


if __name__ == '__main__':
    fail_cli(main)
