import json
import sys
from pathlib import Path
from odm_dense_bundle_metadata import summarize

expected = 'b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44'
result = summarize(Path(sys.argv[1]), expected)
print('::notice::DENSE_METADATA_SUMMARY '+json.dumps({k:result[k] for k in ('manifest_sha256','inventory_count','local_package_count','scope')},sort_keys=True),flush=True)
for item in result['packages']:
    print('::notice::DENSE_METADATA_PACKAGE '+json.dumps(item,sort_keys=True),flush=True)
