import copy
import pytest
from odm_checkpoint_manifest import make_manifest
from odm_checkpoint_preflight import validate


def report():
    images = [{'image': name, 'width': 50, 'height': 40} for name in ('a.jpg', 'b.jpg', 'c.jpg')]
    def p(label, role, x):
        return {'survey': {'label': label, 'role': role, 'x': x, 'y': 2, 'z': .021}, 'images': images}
    return {'checkpoint': p('check', 'checkpoint', 0),
            'nearby_controls': [p(f'c{i}', 'control', i+1) for i in range(3)]}


def test_starter_contains_unannotated_targets_and_requires_preflight():
    m = make_manifest(report(), {'one': ['a.jpg', 'b.jpg'], 'two': ['b.jpg', 'c.jpg']}, 'EPSG:6346')
    assert [p['role'] for p in m['targets']] == ['checkpoint', 'control', 'control', 'control']
    assert all(not p['observations'] for p in m['targets'])
    with pytest.raises(ValueError, match='withheld checkpoint'):
        validate(m)
    for p in m['targets']:
        p['observations'] = [{'image': n, 'px': 1, 'py': 2} for n in ('a.jpg', 'b.jpg', 'c.jpg')]
    gcp, _ = validate(m)
    assert 'check' not in gcp


def test_reject_invalid_groups_and_targets():
    groups = {'one': ['a.jpg', 'b.jpg'], 'two': ['b.jpg', 'c.jpg']}
    with pytest.raises(ValueError, match='occur'):
        make_manifest(report(), {'one': ['a.jpg', 'unknown.jpg'], 'two': groups['two']}, 'EPSG:6346')
    with pytest.raises(ValueError, match='distinct'):
        make_manifest(report(), {'one': ['a.jpg', 'a.jpg'], 'two': groups['two']}, 'EPSG:6346')
    bad = copy.deepcopy(report()); bad['nearby_controls'][0]['survey']['role'] = 'checkpoint'
    with pytest.raises(ValueError, match='role'):
        make_manifest(bad, groups, 'EPSG:6346')
    with pytest.raises(ValueError, match='simple ODM EPSG'):
        make_manifest(report(), groups, 'arbitrary')


@pytest.mark.parametrize('crs', ['EPSG:6346+5703', 'EPSG:6346+5703(GEOID12B)'])
def test_starter_rejects_unverified_compound_vertical_headers(crs):
    with pytest.raises(ValueError, match='compound/geoid'):
        make_manifest(report(), {'one': ['a.jpg', 'b.jpg'], 'two': ['b.jpg', 'c.jpg']}, crs)
