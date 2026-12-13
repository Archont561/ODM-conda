import json
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT, ScaffoldError, sha256
from package_archive import read_package
from prepare_opensfm_notices_trial import NOTICES, prepare_trial, verify_trial_notices
from private_odm_bundle import build_recipe

with tempfile.TemporaryDirectory(prefix='opensfm-notices-trial-', dir='/tmp') as tmp:
    root = Path(tmp)
    stage = root/'stage'
    prepare_trial(stage)
    package = build_recipe(stage/'research/recipes/opensfm-odm/recipe.yaml', 'opensfm-odm', root/'build')
    subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-odm', str(package)], check=True)
    info, payload = read_package(package)
    index = json.loads(info['info/index.json'])
    if not index.get('build', '').startswith('research_notices_opencv413_') or index.get('license') != 'LicenseRef-Unreviewed':
        raise ScaffoldError('Unexpected research identity')
    verify_trial_notices(payload)
    records = {'package_sha256': sha256(package), 'name': index['name'], 'version': index['version'],
               'build': index['build'], 'subdir': index['subdir'], 'license': index['license'],
               'runtime_depends': index['depends'], 'payload_count': len(payload),
               'info_count': len(info), 'notices': NOTICES,
               'validation': ['build_and_package_tests', 'fresh_retest', 'bounded_existing_audit', 'two_notice_hashes']}
    compact = json.dumps(records, sort_keys=True, separators=(',', ':'))
    print('NOTICE_TRIAL_METADATA=' + compact, flush=True)
    print('::notice title=OpenSfM notice trial metadata::' + compact, flush=True)
print('Temporary package and sources discarded; no artifact uploaded.', flush=True)
