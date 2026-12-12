import json
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT, ScaffoldError, sha256
from package_archive import read_package
from prepare_opencv413_research import prepare
from private_odm_bundle import build_recipe

with tempfile.TemporaryDirectory(prefix='full-opensfm-', dir='/tmp') as tmp:
    root = Path(tmp)
    stage = root / 'stage'
    prepare(stage)
    recipe = stage / 'research/recipes/opensfm-odm/recipe.yaml'
    text = recipe.read_text()
    if text.count('>=4.12,<4.13') != 2:
        raise ScaffoldError('Unexpected OpenSfM OpenCV constraints')
    text = text.replace('>=4.12,<4.13', '>=4.13,<4.14')
    marker = 'build:\n  number: 5\n'
    if text.count(marker) != 1:
        raise ScaffoldError('Unexpected OpenSfM build identity')
    text = text.replace(marker, marker + '  string: research_opencv413_${{ hash }}_5\n')
    recipe.write_text('# PRIVATE RESEARCH ONLY\n' + text)
    package = build_recipe(recipe, 'opensfm-odm', root/'build')
    subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-odm', str(package)], check=True)
    info, payload = read_package(package)
    index = json.loads(info['info/index.json'])
    if not index['build'].startswith('research_opencv413_') or not any(
            x.startswith('py-opencv >=4.13,<4.14') for x in index['depends']):
        raise ScaffoldError('Unexpected OpenSfM identity or runtime OpenCV specification')
    database = 'lib/python3.12/site-packages/opensfm/data/sensor_data.sqlite'
    if database not in payload:
        raise ScaffoldError('Full research package is missing SQLite sensor data')
    report = {'name': index['name'], 'version': index['version'], 'build': index['build'],
              'package_sha256': sha256(package), 'sqlite_present': True,
              'sqlite_sha256': __import__('hashlib').sha256(payload[database]).hexdigest(),
              'research_package_tests': 'passed', 'fresh_retest': 'passed', 'research_audit': 'passed',
              'limitations': ['No rights or publication clearance.', 'Not reproducible build evidence.',
                              'No complete feature, dataset or ODM integration validation.']}
    print('::notice::FULL_OPENSFM_RESEARCH '+json.dumps(report, sort_keys=True, separators=(',', ':')), flush=True)
