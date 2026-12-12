import base64
import hashlib
import json
import sys
import zlib
from pathlib import Path
import yaml
from common import ScaffoldError, sha256
from private_odm_bundle import verify
from package_archive import read_package

bundle = Path(sys.argv[1])
verify(bundle, expected_manifest_sha='b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44')
result = {}
for name in ('opensfm-scoped-odm', 'openmvs-dense-research'):
    packages = list((bundle/'channel/linux-64').glob(name+'-*.conda'))
    if len(packages) != 1:
        raise ScaffoldError('Expected one package')
    info, _ = read_package(packages[0])
    data = info['info/recipe/rendered_recipe.yaml']
    rendered = yaml.safe_load(data)
    result[name] = {'package_sha256':sha256(packages[0]),'rendered_recipe_sha256':hashlib.sha256(data).hexdigest(), 'system_tools':rendered['system_tools'], 'dependencies':{}}
    for role in ('build','host'):
        entries=rendered['finalized_dependencies'][role]['resolved']
        result[name]['dependencies'][role]=[{k: x.get(k) for k in ('name','version','build','subdir','sha256','fn')} for x in entries]
    result[name]['embedded_recipe_file_hashes']={k:hashlib.sha256(v).hexdigest() for k,v in info.items() if k.startswith('info/recipe/')}
payload=json.dumps(result,sort_keys=True,separators=(',',':')).encode()
encoded=base64.b64encode(zlib.compress(payload,9)).decode()
chunks=[encoded[i:i+2800] for i in range(0,len(encoded),2800)]
if len(chunks)>45: raise ScaffoldError('Too many output annotations')
print('::notice::CAPTURE_MANIFEST '+json.dumps({'sha256':hashlib.sha256(payload).hexdigest(),'chunks':len(chunks)},separators=(',',':')),flush=True)
start = int(sys.argv[2])
for index in range(start, min(start + 8, len(chunks))):
    print(f'::notice::CAPTURE_CHUNK {index} {chunks[index]}',flush=True)
