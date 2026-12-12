import hashlib
import json
import re
from pathlib import Path

from common import ROOT


def test_anchored_dependency_capture():
    report = json.loads((ROOT / 'research/odm-native-anchored-build-dependencies.json').read_text())
    payload = json.dumps(report['packages'], sort_keys=True, separators=(',', ':')).encode()
    assert hashlib.sha256(payload).hexdigest() == report['payload_sha256']
    expected = {'opensfm-scoped-odm': (48, 232), 'openmvs-dense-research': (49, 208)}
    for name, counts in expected.items():
        package = report['packages'][name]
        assert re.fullmatch('[0-9a-f]{64}', package['package_sha256'])
        for role, count in zip(('build', 'host'), counts):
            entries = package['dependencies'][role]
            assert len(entries) == count
            for entry in entries:
                assert re.fullmatch('[0-9a-f]{64}', entry['sha256'])
                assert all(entry[key] for key in ('name', 'version', 'build', 'subdir', 'fn'))
                assert Path(entry['fn']).name == entry['fn']
        assert package['rendered_recipe_sha256'] == package['embedded_recipe_file_hashes']['info/recipe/rendered_recipe.yaml']
