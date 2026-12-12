import json
import sys
from pathlib import Path
from common import ScaffoldError
from private_odm_bundle import verify
from package_archive import read_package

bundle = Path(sys.argv[1])
verify(bundle, expected_manifest_sha='b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44')
for name in ('opensfm-scoped-odm', 'openmvs-dense-research'):
    packages = list((bundle/'channel/linux-64').glob(name+'-*.conda'))
    if len(packages) != 1:
        raise ScaffoldError('Expected one package')
    info, _ = read_package(packages[0])
    names = sorted(k for k in info if k.startswith('info/recipe/'))
    print('::notice::CAPTURE_INSPECTION '+json.dumps({'name': name, 'recipe_files': names, 'has_repodata_record': 'info/repodata_record.json' in info, 'has_about': 'info/about.json' in info}, separators=(',', ':')), flush=True)
    import yaml
    rendered = yaml.safe_load(info['info/recipe/rendered_recipe.yaml'])
    print('::notice::CAPTURE_KEYS '+json.dumps({'name': name, 'root_keys': sorted(rendered), 'finalized_dependencies_keys': sorted((rendered.get('finalized_dependencies') or {})), 'build_configuration_keys': sorted((rendered.get('build_configuration') or {}))}, separators=(',', ':')), flush=True)
    def shape(x):
        if isinstance(x, dict): return {k: shape(v) for k,v in x.items()}
        if isinstance(x, list): return {'length': len(x), 'first': shape(x[0]) if x else None}
        return type(x).__name__
    print('::notice::CAPTURE_SHAPE '+json.dumps({'name':name,'deps':shape(rendered['finalized_dependencies']),'tools':shape(rendered['system_tools']),'sources':shape(rendered['finalized_sources'])},separators=(',',':')),flush=True)
