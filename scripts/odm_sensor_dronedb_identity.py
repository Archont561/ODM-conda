#!/usr/bin/env python3
"""Compare historical sensor inputs privately; output hashes only, not rights."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from common import ScaffoldError, fail_cli

INPUTS = {
    'opensfm_sqlite': ('45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31', 483328),
    'dronedb_sqlite': ('45e7b0ed2d9978ae236ae522497514ded59ffd83f76bc0180555a36b2562fa31', 483328),
    'dronedb_generator': ('0da673e74a7ffc7b3a3c68ace85ea521dee5cb7c25063d24a5cc4957a6b1714c', 2120),
    'dronedb_root_license': ('86299535d4d06830eb8e53a37d074d7b51345eedfbe7edd89a1656bf35077662', 15580),
}


def snapshot(path: Path, expected: tuple[str, int]) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ScaffoldError('Missing or unsafe input')
    with path.open('rb') as stream:
        data = stream.read(expected[1] + 1)
    if len(data) != expected[1] or hashlib.sha256(data).hexdigest() != expected[0]:
        raise ScaffoldError('Input size or SHA256 mismatch')
    return data


def compare(paths: dict[str, Path]) -> dict:
    if set(paths) != set(INPUTS):
        raise ScaffoldError('Expected all four exact inputs')
    data = {name: snapshot(paths[name], expected) for name, expected in INPUTS.items()}
    return {
        'schema_version': 1,
        'scope': 'metadata only; byte identity and historical evidence, not source lineage or rights',
        'inputs': {name: {'sha256': digest, 'size': size} for name, (digest, size) in INPUTS.items()},
        'sqlite_byte_identical': data['opensfm_sqlite'] == data['dronedb_sqlite'],
        'sqlite_git_blob_sha1': hashlib.sha1(b'blob ' + str(len(data['dronedb_sqlite'])).encode() + b'\0' + data['dronedb_sqlite']).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in INPUTS:
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare({name: getattr(args, name) for name in INPUTS}), indent=2, sort_keys=True))


if __name__ == '__main__':
    fail_cli(main)
