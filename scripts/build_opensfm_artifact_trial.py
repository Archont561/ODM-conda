#!/usr/bin/env python3
"""Build one full-asset non-release OpenSfM research package for private testing."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT, ScaffoldError, fail_cli, rattler, run, sha256
from package_archive import read_package
from prepare_opensfm_notices_trial import prepare_trial, verify_trial_notices
from private_odm_bundle import build_recipe


def build(destination: Path) -> Path:
    if destination.is_symlink() or not destination.is_dir() or any(destination.iterdir()):
        raise ScaffoldError('Artifact directory must be an existing empty directory')
    with tempfile.TemporaryDirectory(prefix='opensfm-artifact-build-') as temp:
        root = Path(temp)
        stage = root/'stage'
        prepare_trial(stage)
        package = build_recipe(stage/'research/recipes/opensfm-odm/recipe.yaml', 'opensfm-odm', root/'build')
        subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-odm', str(package)], check=True)
        info, payload = read_package(package)
        index = json.loads(info['info/index.json'])
        if not index.get('build', '').startswith('research_notices_opencv413_') or index.get('license') != 'LicenseRef-Unreviewed':
            raise ScaffoldError('Unexpected research identity')
        verify_trial_notices(payload)
        target = destination/package.name
        shutil.copyfile(package, target)
        if sha256(target) != sha256(package):
            raise ScaffoldError('Artifact copy checksum mismatch')
        print('Candidate SHA256:', sha256(target), flush=True)
        return target


def test_downloaded(directory: Path, expected: str) -> None:
    if directory.is_symlink() or not directory.is_dir():
        raise ScaffoldError('Invalid artifact directory')
    packages = list(directory.glob('*.conda'))
    if (len(packages) != 1 or packages[0].is_symlink() or not packages[0].is_file()
            or not re.fullmatch(r'[0-9a-f]{64}', expected) or sha256(packages[0]) != expected):
        raise ScaffoldError('Downloaded artifact checksum or count mismatch')
    package = packages[0]
    run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-odm', str(package)])
    verify_trial_notices(read_package(package)[1])
    run([rattler(), 'test', '--package-file', str(package), '--channel', 'conda-forge',
         '--channel-priority', 'strict', '--log-style', 'plain'])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('build', 'test'))
    args = parser.parse_args()
    destination = Path(os.environ['ARTIFACT_DIR'])
    if args.phase == 'build':
        destination.mkdir(exist_ok=False)
        package = build(destination)
        with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as output:
            output.write(f'sha256={sha256(package)}\n')
    else:
        test_downloaded(destination, os.environ['EXPECTED_SHA256'])


if __name__ == '__main__':
    fail_cli(main)
