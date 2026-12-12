#!/usr/bin/env python3
"""Summarize local package license metadata in an independently anchored research bundle.

Metadata and notice counts are not a legal opinion, source correspondence,
license completeness, a review of transitive packages, or release approval.
No contents of package files or source archives are emitted.
"""
import argparse
import json
import re
from pathlib import Path

from common import ScaffoldError, fail_cli, sha256
from package_archive import read_package
from private_odm_bundle import inventory_identities, verify


def package_metadata(index, info, payload, digest):
    if not isinstance(index, dict) or not re.fullmatch(r'[a-f0-9]{64}', digest):
        raise ScaffoldError('Invalid candidate package metadata')
    for key in ('name', 'version', 'build'):
        if not isinstance(index.get(key), str) or not re.fullmatch(r'[A-Za-z0-9_.+-]{1,120}', index[key]):
            raise ScaffoldError('Invalid candidate identity')
    if index.get('subdir') != 'linux-64':
        raise ScaffoldError('Unexpected candidate platform')
    license_value = index.get('license')
    if license_value is None:
        license_value = 'NOT_DECLARED'
    elif not isinstance(license_value, str) or not re.fullmatch(r'[A-Za-z0-9 .+_()/-]{1,200}', license_value):
        license_value = 'UNRECOGNIZED_METADATA'
    notices = [name for name in info if name.startswith('info/licenses/')]
    installed = [name for name in payload if name.startswith('share/licenses/')]
    dist_info = [name for name in payload if re.search(r'(?:^|/)[^/]+\.dist-info/licenses/', name)]
    return {'name': index['name'], 'version': index['version'], 'build': index['build'],
            'sha256': digest, 'declared_license': license_value,
            'metadata_license_file_count': len(notices), 'installed_share_license_file_count': len(installed),
            'installed_dist_info_license_file_count': len(dist_info)}


def summarize(bundle, manifest_sha):
    bundle = Path(bundle)
    if not re.fullmatch(r'[a-f0-9]{64}', manifest_sha or ''):
        raise ScaffoldError('An independent manifest SHA256 is required')
    verify(bundle, expected_manifest_sha=manifest_sha)
    inventory_path = bundle/'conda-inventory.json'
    if inventory_path.is_symlink() or not inventory_path.is_file():
        raise ScaffoldError('Sealed Conda inventory is required')
    identities = inventory_identities(json.loads(inventory_path.read_text()))
    records = {}
    for record in identities:
        if record[0] in records:
            raise ScaffoldError('Duplicate package names in installed inventory')
        records[record[0]] = record
    local = []
    for package in sorted((bundle/'channel/linux-64').glob('*.conda')):
        info, payload = read_package(package)
        try:
            index = json.loads(info['info/index.json'])
        except (KeyError, ValueError) as error:
            raise ScaffoldError('Invalid Conda package index') from error
        entry = package_metadata(index, info, payload, sha256(package))
        expected_filename = f"{entry['name']}-{entry['version']}-{entry['build']}.conda"
        if package.name != expected_filename:
            raise ScaffoldError('Package filename and index differ')
        record = records.get(entry['name'])
        if record is None or tuple(record[:4]) != (entry['name'], entry['version'], entry['build'], entry['sha256']):
            raise ScaffoldError('Local package does not match sealed installed inventory')
        local.append(entry)
    if len({entry['name'] for entry in local}) != len(local):
        raise ScaffoldError('Duplicate local package names')
    return {'schema_version': 1, 'manifest_sha256': manifest_sha, 'inventory_count': len(identities),
            'local_package_count': len(local), 'packages': local,
            'scope': 'Research binary metadata only; not source correspondence, license completeness, transitive review or publication approval.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    args = parser.parse_args()
    print(json.dumps(summarize(args.bundle, args.manifest_sha256), indent=2, sort_keys=True))


if __name__ == '__main__':
    fail_cli(main)
