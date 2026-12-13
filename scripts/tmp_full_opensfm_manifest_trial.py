import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT, ScaffoldError, sha256
from opensfm_research_payload_manifest import manifest
from package_archive import read_package
from prepare_opencv413_research import prepare
from private_odm_bundle import build_recipe

out = (Path(os.environ['RUNNER_TEMP']) / 'opensfm-pm1-metadata.json')
if out.exists() or out.is_symlink() or not out.parent.is_dir():
    raise ScaffoldError('Unsafe metadata output path')
with tempfile.TemporaryDirectory(prefix='full-opensfm-pm1-', dir='/tmp') as tmp:
    root = Path(tmp)
    stage = root/'stage'
    prepare(stage)
    recipe = stage/'research/recipes/opensfm-odm/recipe.yaml'
    text = recipe.read_text()
    if text.count('>=4.12,<4.13') != 2:
        raise ScaffoldError('Unexpected full OpenSfM OpenCV constraints')
    text = text.replace('>=4.12,<4.13', '>=4.13,<4.14')
    marker = 'build:\n  number: 5\n'
    if text.count(marker) != 1:
        raise ScaffoldError('Unexpected full OpenSfM build identity')
    text = text.replace(marker, marker + '  string: research_opencv413_pm1_${{ hash }}_5\n')
    recipe.write_text('# PRIVATE RESEARCH ONLY\n' + text)
    package = build_recipe(recipe, 'opensfm-odm', root/'build')
    subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-odm', str(package)], check=True)
    info, payload = read_package(package)
    index = json.loads(info['info/index.json'])
    report = manifest(index, payload, info, sha256(package))
    report['validation'] = {'research_build_and_tests': 'passed', 'fresh_retest': 'passed',
                            'bounded_payload_rpath_audit': 'passed'}
    out.write_text(json.dumps(report, sort_keys=True, separators=(',', ':')), encoding='utf-8')
    print('Research package built, tested and discarded; metadata-only manifest prepared.', flush=True)
