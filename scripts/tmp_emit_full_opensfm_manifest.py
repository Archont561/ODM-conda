import base64
import hashlib
import json
import os
import sys
import zlib
from pathlib import Path
from common import ScaffoldError

raw = (Path(os.environ['RUNNER_TEMP']) / 'opensfm-pm1-metadata.json').read_bytes()
encoded = base64.b64encode(zlib.compress(raw, 9)).decode('ascii')
chunks = [encoded[i:i+2800] for i in range(0, len(encoded), 2800)]
if not chunks or len(chunks) > 16:
    raise ScaffoldError('Unexpected metadata chunk count')
print('::notice::PM1_MANIFEST '+json.dumps({'sha256': hashlib.sha256(raw).hexdigest(),
                                            'chunks': len(chunks)}, separators=(',', ':')), flush=True)
start = int(sys.argv[1])
for i in range(start, min(start+8, len(chunks))):
    print(f'::notice::PM1_CHUNK {i} {chunks[i]}', flush=True)
