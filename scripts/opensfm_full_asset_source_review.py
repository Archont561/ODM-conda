#!/usr/bin/env python3
"""Compare seven full-asset source bytes to a historical package manifest.

This is a digest/identity check only: not a grant, legal advice, reproducible
binary, corresponding-source offer, or permission to distribute any asset.
"""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path

from common import ScaffoldError, fail_cli, sha256

MANIFEST_SHA256 = '5ad9d1c89a8f7ba7f23ecd92ffa841e7b844d3cb634d2f260c81991c30c68201'
SOURCE_SHA256 = '2bd9ec9ed20c5b426ff2808734e0a8849e2375038e378105f97128e48d704f8e'
ARCHIVE_ROOT = 'OpenSfM-c5328439465e6ace011f39077d1077d7b1cdd65d/'
PACKAGE_ROOT = 'lib/python3.12/site-packages/opensfm/'
ASSETS = ('data/bow/bow_hahog_root_uchar_10000.npz',
          'data/bow/bow_hahog_root_uchar_64.npz',
          'data/sensor_data.json', 'data/sensor_data_detailed.json',
          'data/sensor_data.sqlite', 'data/sensor_data.readme.txt',
          'data/camera_calibration.yaml')
MAX_MEMBER_SIZE = 50_000_000


def compare(archive, manifest, expected_sha=SOURCE_SHA256, archive_root=ARCHIVE_ROOT, expected_manifest_sha=MANIFEST_SHA256):
    archive = Path(archive)
    if archive.is_symlink() or not archive.is_file() or sha256(archive) != expected_sha:
        raise ScaffoldError('Unexpected OpenSfM source archive')
    if not isinstance(manifest,dict) or not isinstance(manifest.get('payload'),list):
        raise ScaffoldError('Invalid historical manifest')
    canonical = json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()
    if hashlib.sha256(canonical).hexdigest() != expected_manifest_sha:
        raise ScaffoldError('Historical manifest digest mismatch')
    expected = {}
    for entry in manifest['payload']:
        if not isinstance(entry,dict): raise ScaffoldError('Invalid historical member')
        name = entry.get('path')
        if not isinstance(name, str): raise ScaffoldError('Invalid historical member path')
        if name in expected: raise ScaffoldError('Duplicate historical member')
        expected[name] = entry
    result=[]
    with tarfile.open(archive, 'r:gz') as tar:
        for asset in ASSETS:
            key=archive_root+'opensfm/'+asset
            matches=[m for m in tar.getmembers() if m.name == key]
            if len(matches)!=1 or not matches[0].isfile() or matches[0].size > MAX_MEMBER_SIZE:
                raise ScaffoldError('Missing or unsafe source asset')
            stream=tar.extractfile(matches[0])
            if stream is None: raise ScaffoldError('Cannot read source asset')
            with stream: data=stream.read(MAX_MEMBER_SIZE+1)
            digest=hashlib.sha256(data).hexdigest()
            record=expected.get(PACKAGE_ROOT+asset)
            if (not isinstance(record,dict) or record.get('size') != len(data) or record.get('sha256') != digest):
                raise ScaffoldError('Historical package/source asset mismatch')
            result.append({'asset':asset,'size':len(data),'sha256':digest,'matches_historical_manifest':True})
    package=manifest.get('package',{})
    if not isinstance(package,dict) or not isinstance(package.get('sha256'),str):
        raise ScaffoldError('Missing historical package identity')
    return {'source_archive_sha256':expected_sha,'historical_manifest_sha256':expected_manifest_sha,'historical_package_sha256':package['sha256'],
            'assets':result,'scope':'source bytes compared with metadata of discarded historical research package; not rights or release approval'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(compare(args.archive,json.loads(args.manifest.read_text())),indent=2,sort_keys=True))


if __name__ == '__main__': fail_cli(main)
