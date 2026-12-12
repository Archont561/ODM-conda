import json
import sys
from pathlib import Path
from odm_dense_bundle_metadata import summarize

expected = 'b1beb65ddababc4106e6a3170b188b5308cd7dccfd68aff18eb57e74fa181d44'
result = summarize(Path(sys.argv[1]), expected)
print('::notice::DENSE_METADATA_SUMMARY '+json.dumps({k:result[k] for k in ('manifest_sha256','inventory_count','local_package_count','scope')},sort_keys=True),flush=True)
for start in range(0, len(result['packages']), 5):
    batch = json.dumps({'start': start, 'packages': result['packages'][start:start+5]}, sort_keys=True, separators=(',', ':'))
    if len(batch) > 3500:
        raise ValueError('Metadata annotation exceeds safe size')
    print('::notice::DENSE_METADATA_BATCH '+batch,flush=True)

# Include Python distribution-license path counts in the metadata report.
