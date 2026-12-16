#!/usr/bin/env python3
"""Run a bounded Seneca reconstruction with one downloaded research artifact."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from common import ROOT, ScaffoldError, fail_cli, run, sha256
from package_archive import read_package
from private_conda_channel import create
from private_odm_bundle import loopback

DATASET = 'https://github.com/OpenDroneMap/odm_data_seneca.git'
REVISION = '9220acfdca75cc5e2dd6d27fe48550c5ae0877f2'
BUILD = 'research_notices_opencv413_873e7db_5'
EXPECTED_SHA256 = 'decbfa326b777d2f7ab84a49e5ba8b8a10e24526caaba004557a79077cbab28a'


def summarize(path: Path) -> dict:
    try:
        reconstructions = json.loads(path.read_text())
        if not isinstance(reconstructions, list):
            raise ValueError('Expected reconstruction list')
        counts = [(len(item['shots']), len(item['points'])) for item in reconstructions]
        registered = {name for item in reconstructions for name in item['shots']}
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ScaffoldError('Missing or invalid reconstruction') from error
    if not any(shots >= 2 and points >= 1 for shots, points in counts):
        raise ScaffoldError('Reconstruction has fewer than two shots or no points')
    return {'reconstructions': len(counts), 'largest_shot_count': max(x[0] for x in counts),
            'component_shot_counts': [x[0] for x in counts], 'registered_unique_images': len(registered),
            'point_count': sum(x[1] for x in counts)}


def main() -> None:
    artifact = Path(os.environ['ARTIFACT_DIR'])
    packages = list(artifact.glob('*.conda'))
    if artifact.is_symlink() or len(packages) != 1 or packages[0].is_symlink() or not packages[0].is_file():
        raise ScaffoldError('Expected one downloaded research package')
    package = packages[0]
    info, _ = read_package(package)
    index = json.loads(info['info/index.json'])
    if (index.get('name'), index.get('version'), index.get('build'), index.get('license')) != ('opensfm-odm', '0.5.2', BUILD, 'LicenseRef-Unreviewed'):
        raise ScaffoldError('Unexpected candidate identity')
    digest = sha256(package)
    if digest != EXPECTED_SHA256:
        raise ScaffoldError('Artifact differs from the previously tested candidate')
    with tempfile.TemporaryDirectory(prefix='opensfm-dataset-test-') as tmp:
        root = Path(tmp)
        channel = root/'channel'
        create([package], channel)
        project = root/'project'
        project.mkdir()
        with loopback(channel, 48179) as url:
            (project/'pixi.toml').write_text('[workspace]\nname = "opensfm-research-test"\nversion = "0.1.0"\nchannels = ["' + url + '", "conda-forge"]\nplatforms = ["linux-64"]\n\n[dependencies]\nopensfm-odm = { version = "==0.5.2", build = "' + BUILD + '" }\n')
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
            dataset = root/'dataset'
            (dataset/'images').mkdir(parents=True)
            for number in range(446, 470):
                name = f'IMG_{number:04d}.jpg'
                with (dataset/'images'/name).open('wb') as stream:
                    subprocess.run(['git', '-C', str(repo), 'show', REVISION + ':images/' + name], stdout=stream, check=True)
            clean_env = env.copy()
            clean_env.pop('PYTHONPATH', None)
            clean_env.pop('PYTHONHOME', None)
            clean_env['PATH'] = str(prefix/'bin') + os.pathsep + os.defpath
            for count in (24,):
                variant = root/f'images-{count}'
                (variant/'images').mkdir(parents=True)
                for number in range(446, 446 + count):
                    name = f'IMG_{number:04d}.jpg'
                    shutil.copyfile(dataset/'images'/name, variant/'images'/name)
                (variant/'config.yaml').write_text('processes: 2\nfeature_process_size: 1024\nmatching_gps_neighbors: 0\nmatching_gps_distance: 0\n')
                for command in ('extract_metadata', 'detect_features', 'match_features', 'create_tracks', 'reconstruct'):
                    run([str(prefix/'bin/opensfm'), command, str(variant)], env=clean_env)
                result = summarize(variant/'reconstruction.json')
                output = subprocess.check_output([str(prefix/'bin/python'), str(ROOT/'scripts/opensfm_registration_diagnostics.py'), str(variant)], env=clean_env, text=True)
                result.update(json.loads(output))
                result.update({'package_sha256': digest, 'dataset_commit': REVISION, 'image_count': count, 'matching_gps_distance': 0,
                               'scope': 'OpenSfM sparse reconstruction; pair records do not measure physical overlap or accuracy'})
                print('::notice title=OpenSfM registration diagnostics::' + json.dumps(result, sort_keys=True, separators=(',', ':')), flush=True)
                diagnostic = root/'resection-metadata.json'
                run([str(prefix/'bin/python'), str(ROOT/'scripts/opensfm_resection_diagnostics.py'), str(variant), 'IMG_0455.jpg', str(diagnostic)], env=clean_env)
                metadata = json.loads(diagnostic.read_text())
                metadata['package_sha256'] = digest
                metadata['dataset_commit'] = REVISION
                print('::notice title=OpenSfM resection diagnostics::' + json.dumps(metadata, sort_keys=True, separators=(',', ':')), flush=True)
                trace_path = root/'track-trace-metadata.json'
                run([str(prefix/'bin/python'), str(ROOT/'scripts/opensfm_track_trace.py'), str(variant), 'IMG_0455.jpg', str(trace_path)], env=clean_env)
                trace = json.loads(trace_path.read_text())
                trace['package_sha256'] = digest
                trace['dataset_commit'] = REVISION
                print('::notice title=OpenSfM track trace::' + json.dumps(trace, sort_keys=True, separators=(',', ':')), flush=True)
                distribution_path = root/'feature-distribution.json'
                run([str(prefix/'bin/python'), str(ROOT/'scripts/opensfm_feature_distribution.py'), str(variant), 'IMG_0455.jpg', str(distribution_path)], env=clean_env)
                distribution = json.loads(distribution_path.read_text())
                distribution['package_sha256'] = digest
                distribution['dataset_commit'] = REVISION
                print('::notice title=OpenSfM feature distribution::' + json.dumps(distribution, sort_keys=True, separators=(',', ':')), flush=True)
                geometry_path = root/'pair-geometry.json'
                run([str(prefix/'bin/python'), str(ROOT/'scripts/opensfm_pair_geometry.py'), str(variant), 'IMG_0455.jpg', str(geometry_path)], env=clean_env)
                geometry = json.loads(geometry_path.read_text())
                geometry['package_sha256'] = digest
                geometry['dataset_commit'] = REVISION
                print('::notice title=OpenSfM pair geometry::' + json.dumps(geometry, sort_keys=True, separators=(',', ':')), flush=True)




if __name__ == '__main__':
    fail_cli(main)
