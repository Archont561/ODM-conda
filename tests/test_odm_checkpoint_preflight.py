import copy
import pytest
from odm_checkpoint_preflight import validate


def sample():
    images = [{'name': n, 'width': 100, 'height': 80} for n in ('a.jpg', 'b.jpg', 'c.jpg')]
    targets = []
    for i in range(4):
        targets.append({'label': f'p{i}', 'role': 'control' if i < 3 else 'checkpoint',
                        'x': i, 'y': i + 3, 'z': 0.021,
                        'observations': [{'image': n, 'px': 20, 'py': 30} for n in ('a.jpg', 'b.jpg', 'c.jpg')]})
    return {'crs': 'EPSG:6346', 'groups': {'one': images[:2], 'two': images[1:]}, 'targets': targets}


def test_checkpoints_never_enter_gcp_file():
    result, counts = validate(sample())
    assert len(result.splitlines()) == 10
    assert 'p3' not in result
    assert counts == {'one': {'control': 3, 'checkpoint': 1}, 'two': {'control': 3, 'checkpoint': 1}}


@pytest.mark.parametrize('change,match', [
    (lambda m: m['targets'][3].update(label='p0'), 'duplicate target label'),
    (lambda m: m['targets'][3].update(x=0, y=3), 'duplicate target position'),
    (lambda m: m['targets'][3]['observations'][0].update(px=100), 'outside image'),
    (lambda m: m['targets'][0].update(z=float('nan')), 'finite'),
    (lambda m: m['targets'][3].update(observations=[]), 'withheld checkpoint'),
    (lambda m: m['groups']['two'].__setitem__(0, {'name': 'b.jpg', 'width': 101, 'height': 80}), 'inconsistent dimensions'),
    (lambda m: m.update(crs='unknown'), 'simple EPSG'),
    (lambda m: m.update(crs='EPSG:6346+5703'), 'compound/geoid'),
    (lambda m: m.update(crs='EPSG:6346+5703(GEOID12B)'), 'compound/geoid'),
    (lambda m: m['targets'][0]['observations'][0].update(image='../a.jpg'), 'safe single tokens'),
])
def test_rejects_inconsistent_manifests(change, match):
    m = copy.deepcopy(sample()); change(m)
    with pytest.raises(ValueError, match=match):
        validate(m)


def test_cli_never_overwrites_output(tmp_path):
    import json
    import subprocess
    import sys
    from pathlib import Path
    script = Path(__file__).resolve().parents[1] / 'scripts/odm_checkpoint_preflight.py'
    manifest = tmp_path / 'manifest.json'; manifest.write_text(json.dumps(sample()))
    out = tmp_path / 'gcps.txt'; out.write_text('preserve')
    run = subprocess.run([sys.executable, str(script), str(manifest), str(out)], capture_output=True, text=True)
    assert run.returncode != 0
    assert out.read_text() == 'preserve'
