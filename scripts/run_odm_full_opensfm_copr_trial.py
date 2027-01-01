#!/usr/bin/env python3
"""Private ODM fast-orthophoto smoke with the exact full OpenSfM artifact."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from audit_open_research import verify_index
from common import ROOT, ScaffoldError, fail_cli, run, sha256
from package_archive import read_package
from prepare_opensfm_notices_trial import verify_trial_notices
import private_odm_bundle as bundle
from run_opensfm_artifact_dataset import BUILD, EXPECTED_SHA256
from run_opensfm_copr_artifact_test import DATASET, REVISION, select_images

OLD_SPEC = '    - opensfm-scoped-odm ==0.5.2 research_*'
NEW_SPEC = '    - opensfm-odm ==0.5.2 ' + BUILD


def change_spec(recipe: Path) -> None:
    text = recipe.read_text()
    if text.count(OLD_SPEC) != 1 or NEW_SPEC in text:
        raise ScaffoldError('Unexpected ODM research OpenSfM specification')
    recipe.write_text(text.replace(OLD_SPEC, NEW_SPEC))


def verify_candidate_index(index: object) -> None:
    verify_index('opensfm-odm', index)
    if index.get('build') != BUILD or index.get('license') != 'LicenseRef-Unreviewed':
        raise ScaffoldError('Unexpected full OpenSfM candidate identity')


def verify_candidate(path: Path) -> None:
    if path.is_symlink() or not path.is_file() or sha256(path) != EXPECTED_SHA256:
        raise ScaffoldError('Full OpenSfM candidate checksum mismatch')
    info, payload = read_package(path)
    verify_candidate_index(json.loads(info['info/index.json']))
    verify_trial_notices(payload)
    run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-odm', str(path)])


def retarget_audit(command: list, candidate: Path) -> tuple[list, bool]:
    if (len(command) == 4 and command[1] == str(ROOT/'scripts/audit_open_research.py')
            and command[2] == 'opensfm-scoped-odm'):
        if Path(command[3]) != candidate:
            raise ScaffoldError('Unexpected scoped OpenSfM audit target')
        return [command[0], command[1], 'opensfm-odm', command[3]], True
    return command, False


def main() -> None:
    artifact = Path(os.environ['ARTIFACT_DIR'])
    packages = list(artifact.glob('*.conda'))
    if artifact.is_symlink() or len(packages) != 1:
        raise ScaffoldError('Expected one downloaded candidate')
    candidate = packages[0]
    verify_candidate(candidate)
    original_build = bundle.build_recipe
    original_run = bundle.run
    original_configure = bundle.configure_odm_research_recipe
    substitutions = []
    configured = []
    audited = []
    phase = ["setup"]

    def build_recipe(recipe, name, work, *, skip_tests=False):
        phase[0] = 'build_' + name
        if name == 'opensfm-scoped-odm':
            if skip_tests or substitutions:
                raise ScaffoldError('Unexpected OpenSfM substitution')
            substitutions.append(True)
            return candidate
        return original_build(recipe, name, work, skip_tests=skip_tests)

    def configure(recipe, **kwargs):
        phase[0] = 'configure_odm'
        original_configure(recipe, **kwargs)
        change_spec(recipe)
        configured.append(True)

    def run_bundle_command(command, **kwargs):
        command, changed = retarget_audit(command, candidate)
        if changed:
            if audited:
                raise ScaffoldError('Full OpenSfM audit was invoked more than once')
            audited.append(True)
            phase[0] = 'full_opensfm_audit'
        return original_run(command, **kwargs)

    with tempfile.TemporaryDirectory(prefix='odm-full-opensfm-copr-') as tmp:
        root = Path(tmp)
        repo = root/'source'
        repo.mkdir()
        run(['git', '-C', str(repo), 'init', '-q'])
        run(['git', '-C', str(repo), 'remote', 'add', 'origin', DATASET])
        run(['git', '-C', str(repo), 'fetch', '--quiet', '--depth=1', '--filter=blob:none', 'origin', REVISION])
        actual = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'FETCH_HEAD'], text=True).strip()
        if actual != REVISION:
            raise ScaffoldError('Unexpected dataset commit')
        tree = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only', REVISION, '--', 'images'], text=True)
        names = select_images(tree)
        dataset = root/'dataset'
        (dataset/'images').mkdir(parents=True)
        for path in names:
            with (dataset/path).open('wb') as output:
                subprocess.run(['git', '-C', str(repo), 'show', REVISION + ':' + path], stdout=output, check=True)
        try:
            with patch.object(bundle, 'build_recipe', build_recipe), patch.object(bundle, 'configure_odm_research_recipe', configure), patch.object(bundle, 'verify_opensfm_opencv413_index', verify_candidate_index), patch.object(bundle, 'run', run_bundle_command):
                bundle.build(root/'bundle', bundle.PORT, dataset, runtime_profile='reduced',
                             reduced_jxl=True, openmvs_variant='tetraflow')
        except (ScaffoldError, OSError, ValueError, subprocess.CalledProcessError) as error:
            print('::error title=ODM integration phase::' + json.dumps({'phase': phase[0], 'error_type': type(error).__name__}, sort_keys=True), flush=True)
            raise
        if len(substitutions) != 1 or len(configured) != 1 or len(audited) != 1:
            raise ScaffoldError('Full candidate substitution and audit were not performed exactly once')
        result = {'package_sha256': EXPECTED_SHA256, 'dataset_commit': REVISION, 'image_count': len(names),
                  'validation': ['build_component_packages', 'odm_package_retest', 'fresh_locked_relocated_replay',
                                 'odm_fast_orthophoto_copr', 'raster_sanity'],
                  'scope': 'Private research fast orthophoto only; no dense pipeline, GCP/accuracy validation, full ODM, reproducibility, rights or release approval'}
        print('::notice title=ODM full OpenSfM COPR trial::' + json.dumps(result, sort_keys=True, separators=(',', ':')), flush=True)
    print('Private bundle, dataset and outputs discarded; no artifact uploaded.', flush=True)


if __name__ == '__main__':
    fail_cli(main)
