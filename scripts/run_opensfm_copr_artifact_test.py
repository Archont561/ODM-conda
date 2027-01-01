#!/usr/bin/env python3
"""Test a retained OpenSfM research package on the pinned full COPR image set."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from common import ROOT, ScaffoldError, fail_cli, run, sha256
from package_archive import read_package
from private_conda_channel import create
from private_odm_bundle import loopback
from run_opensfm_artifact_dataset import BUILD, EXPECTED_SHA256, summarize

DATASET = 'https://github.com/OpenDroneMap/odm_data_copr.git'
REVISION = '97cd18478ca1885f5713a11bf98d4bf96308b399'


def select_images(tree: str) -> list[str]:
    names = tree.splitlines()
    if len(names) != 41 or len(set(names)) != 41 or not all(re.fullmatch(r'images/[A-Za-z0-9_.-]+\.jpg', p) for p in names):
        raise ScaffoldError('Expected exactly 41 safe COPR JPEG paths')
    return sorted(names)


def main() -> None:
    artifact = Path(os.environ['ARTIFACT_DIR'])
    packages = list(artifact.glob('*.conda'))
    if artifact.is_symlink() or len(packages) != 1 or packages[0].is_symlink() or not packages[0].is_file():
        raise ScaffoldError('Expected one downloaded research package')
    package = packages[0]
    digest = sha256(package)
    info, _ = read_package(package)
    index = json.loads(info['info/index.json'])
    if digest != EXPECTED_SHA256 or (index.get('name'), index.get('version'), index.get('build'), index.get('license')) != ('opensfm-odm', '0.5.2', BUILD, 'LicenseRef-Unreviewed'):
        raise ScaffoldError('Artifact checksum or identity mismatch')
    with tempfile.TemporaryDirectory(prefix='opensfm-copr-test-') as tmp:
        root = Path(tmp)
        channel = root/'channel'
        create([package], channel)
        project = root/'project'
        project.mkdir()
        with loopback(channel, 48179) as url:
            (project/'pixi.toml').write_text('[workspace]\nname = "opensfm-copr-test"\nversion = "0.1.0"\nchannels = ["' + url + '", "conda-forge"]\nplatforms = ["linux-64"]\n\n[dependencies]\nopensfm-odm = { version = "==0.5.2", build = "' + BUILD + '" }\n')
            env = os.environ.copy()
            env['HOME'] = str(root/'home')
            env['XDG_CACHE_HOME'] = str(root/'cache')
            (root/'home').mkdir()
            run(['pixi', 'install', '--manifest-path', str(project/'pixi.toml')], env=env)
            prefix = project/'.pixi/envs/default'
            records = list((prefix/'conda-meta').glob('opensfm-odm-*.json'))
            if len(records) != 1:
                raise ScaffoldError('Candidate was not installed exactly once')
            record = json.loads(records[0].read_text())
            if record.get('build') != BUILD or record.get('sha256') != digest:
                raise ScaffoldError('Installed candidate identity or package hash mismatch')
            repo = root/'dataset-repo'
            repo.mkdir()
            run(['git', '-C', str(repo), 'init', '-q'])
            run(['git', '-C', str(repo), 'remote', 'add', 'origin', DATASET])
            run(['git', '-C', str(repo), 'fetch', '--quiet', '--depth=1', '--filter=blob:none', 'origin', REVISION])
            revision = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'FETCH_HEAD'], text=True).strip()
            if revision != REVISION:
                raise ScaffoldError('Unexpected dataset commit')
            tree = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only', REVISION, '--', 'images'], text=True)
            names = select_images(tree)
            dataset = root/'dataset'
            (dataset/'images').mkdir(parents=True)
            for path in names:
                with (dataset/path).open('wb') as stream:
                    subprocess.run(['git', '-C', str(repo), 'show', REVISION + ':' + path], stdout=stream, check=True)
            (dataset/'config.yaml').write_text('processes: 2\nfeature_process_size: 1024\nmatching_gps_neighbors: 0\nmatching_gps_distance: 0\n')
            clean_env = env.copy()
            clean_env.pop('PYTHONPATH', None)
            clean_env.pop('PYTHONHOME', None)
            clean_env['PATH'] = str(prefix/'bin') + os.pathsep + os.defpath
            for command in ('extract_metadata', 'detect_features', 'match_features', 'create_tracks', 'reconstruct'):
                run([str(prefix/'bin/opensfm'), command, str(dataset)], env=clean_env)
            result = summarize(dataset/'reconstruction.json')
            output = subprocess.check_output([str(prefix/'bin/python'), str(ROOT/'scripts/opensfm_registration_diagnostics.py'), str(dataset)], env=clean_env, text=True)
            diag = json.loads(output)
            for key in ('attempted_pairs', 'possible_pairs', 'nonempty_pairs'):
                result[key] = diag[key]
            result['match_graph_component_sizes'] = sorted((len(c) for c in diag['match_graph_components']), reverse=True)
            result['unregistered_count'] = len(diag['unregistered'])
            result.update({'dataset_commit': REVISION, 'image_count': len(names), 'package_sha256': digest,
                           'scope': 'Sparse OpenSfM research test, no GCP or accuracy validation, no full ODM integration, no rights or release approval'})
            print('::notice title=OpenSfM COPR artifact test::' + json.dumps(result, sort_keys=True, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    fail_cli(main)
