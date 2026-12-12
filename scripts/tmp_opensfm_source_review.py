import json
import subprocess
import sys
from pathlib import Path
from common import ROOT, ScaffoldError, sha256
from opensfm_package_source_compare import review

bundle = Path(sys.argv[1])
anchor = 'b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44'
result = review(bundle, anchor, Path(sys.argv[2]))
comparison = result['comparison']
if len(comparison['source_missing']) > 15 or len(comparison['source_different']) > 15:
    comparison['source_missing_count'] = len(comparison['source_missing'])
    comparison['source_different_count'] = len(comparison['source_different'])
    comparison['source_missing'] = comparison['source_missing'][:15]
    comparison['source_different'] = comparison['source_different'][:15]
    comparison['list_truncated'] = True
print('::notice::OPENSFM_COMPARE '+json.dumps(result, sort_keys=True, separators=(',', ':')), flush=True)
opensfm = list((bundle/'channel/linux-64').glob('opensfm-scoped-odm-*.conda'))
if len(opensfm) != 1 or sha256(opensfm[0]) != 'c4832a6d3a108add017b8915225574ad14890fd771e3d92d6abe28e2d25cdb6e':
    raise ScaffoldError('Unexpected scoped OpenSfM package')
subprocess.run([sys.executable, str(ROOT/'scripts/audit_open_research.py'), 'opensfm-scoped-odm', str(opensfm[0])], check=True, capture_output=True)
print('::notice::OPENSFM_AUDIT '+json.dumps({'package_sha256':sha256(opensfm[0]), 'research_audit':'passed', 'scope':'scoped payload, selected vmem files/notices, assets and RPATH only; not full source correspondence or rights'}, sort_keys=True), flush=True)
packages = list((bundle/'channel/linux-64').glob('openmvs-dense-research-*.conda'))
if len(packages) != 1 or sha256(packages[0]) != 'dd559fa89e7712fb133ed1cee89a67fde431dec7d63722c2d3721dd050ea7c4e':
    raise ScaffoldError('Unexpected dense OpenMVS package')
subprocess.run([sys.executable, str(ROOT/'scripts/audit_openmvs_dense_research.py'), str(packages[0])], check=True, capture_output=True)
print('::notice::OPENMVS_REVIEW '+json.dumps({'package_sha256':sha256(packages[0]), 'research_audit':'passed', 'scope':'selected metadata notices, payload and RPATH only; not source correspondence or rights'}, sort_keys=True), flush=True)
