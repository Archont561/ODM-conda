import json
import subprocess
import sys
import tempfile
from pathlib import Path
from common import ROOT, ScaffoldError, fetch_pinned_archive, sha256
from odm_native_rebuild_compare import compare_packages
from opensfm_graph_policy import PRIMARY
from opensfm_reduced_candidate import make_candidate
from opensfm_reduced_recipe import prepare as prepare_candidate
from package_archive import read_package
from prepare_opencv413_research import prepare as prepare_abi
from private_odm_bundle import build_recipe, verify, verify_opensfm_opencv413_index

bundle = Path(sys.argv[1])
anchor = 'b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44'
verify(bundle, expected_manifest_sha=anchor)
with tempfile.TemporaryDirectory(prefix='native-rebuild-', dir='/tmp') as temporary:
    root = Path(temporary)
    stage = root/'stage'; prepare_abi(stage)
    original = fetch_pinned_archive('opensfm', PRIMARY, root/'cache')
    candidate = root/'reduced.tar.gz'; make_candidate(original, candidate)
    prepared = root/'prepared'; prepare_candidate(original, candidate, prepared, root=stage)
    rebuilt_sfm = build_recipe(prepared/'packaging/research/recipes/opensfm-scoped-odm/recipe.yaml', 'opensfm-scoped-odm', root/'opensfm')
    info, _ = read_package(rebuilt_sfm); verify_opensfm_opencv413_index(json.loads(info['info/index.json']))
    subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-scoped-odm', str(rebuilt_sfm)], check=True)
    rebuilt_mvs = build_recipe(ROOT/'research/recipes/openmvs-dense-research/recipe.yaml', 'openmvs-dense-research', root/'openmvs')
    subprocess.run([sys.executable, str(ROOT/'scripts/audit_openmvs_dense_research.py'), str(rebuilt_mvs)], check=True)
    for kind, name, built in (('opensfm', 'opensfm-scoped-odm', rebuilt_sfm), ('openmvs', 'openmvs-dense-research', rebuilt_mvs)):
        original_packages = list((bundle/'channel/linux-64').glob(name+'-*.conda'))
        if len(original_packages) != 1: raise ScaffoldError('Expected one original package')
        report = compare_packages(original_packages[0], built, kind)
        report['source_candidate_sha256'] = sha256(candidate) if kind == 'opensfm' else None
        files = report['native_comparison'].pop('files')
        encoded = json.dumps(report, sort_keys=True, separators=(',', ':'))
        print('::notice::NATIVE_REBUILD_'+kind.upper()+' '+encoded, flush=True)
        for start in range(0, len(files), 3):
            batch = json.dumps({'kind': kind, 'start': start, 'files': files[start:start+3]}, sort_keys=True, separators=(',', ':'))
            if len(batch) > 3500: raise ScaffoldError('Comparison annotation too long')
            print('::notice::NATIVE_REBUILD_FILES '+batch, flush=True)
