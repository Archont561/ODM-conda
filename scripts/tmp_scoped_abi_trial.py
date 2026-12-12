import json
import subprocess
import sys
import tempfile
from pathlib import Path
from common import ROOT, fetch_pinned_archive, sha256
from opensfm_graph_policy import PRIMARY
from opensfm_reduced_candidate import make_candidate
from opensfm_reduced_recipe import prepare as prepare_candidate
from prepare_opencv413_research import prepare as prepare_abi
from private_odm_bundle import build_recipe, verify_opensfm_opencv413_index
from package_archive import read_package

with tempfile.TemporaryDirectory(prefix='odm-abi-', dir='/tmp') as temporary:
    root = Path(temporary)
    stage = root/'stage'; prepare_abi(stage)
    original = fetch_pinned_archive('opensfm', PRIMARY, root/'cache')
    candidate = root/'reduced.tar.gz'; make_candidate(original, candidate)
    prepared = root/'prepared'; prepare_candidate(original, candidate, prepared, root=stage)
    recipe = prepared/'packaging/research/recipes/opensfm-scoped-odm/recipe.yaml'
    package = build_recipe(recipe, 'opensfm-scoped-odm', root/'build')
    info, _ = read_package(package); index = json.loads(info['info/index.json'])
    verify_opensfm_opencv413_index(index)
    subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-scoped-odm', str(package)], check=True)
    report = {'name': index['name'], 'version': index['version'], 'build': index['build'],
              'sha256': sha256(package), 'candidate_source_sha256': sha256(candidate),
              'opencv_spec': 'py-opencv >=4.13,<4.14',
              'scope': 'private research only; no release or rights approval'}
    print('::notice::SCOPED_ABI_REPORT '+json.dumps(report, sort_keys=True), flush=True)
