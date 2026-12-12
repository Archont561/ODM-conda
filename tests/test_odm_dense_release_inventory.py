import pytest

from odm_dense_release_inventory import GATES, inventory


def test_direct_inventory_does_not_transfer_registry_gates_to_research_build():
    recipe = {'package': {'name': 'odm-dense-research', 'version': '3.6.2'},
              'build': {'string': 'research_6'},
              'requirements': {'run': ['dem2points ==1 research_*_1', 'private-research ==2', 'gdal']}}
    registry = {'components': {'dem2points': {'version': '1', 'build_number': 2,
                                                 'release_checks': {gate: True for gate in GATES}}}}
    report = inventory(recipe, registry)
    entries = {entry['name']: entry for entry in report['direct_run_requirements']}
    assert entries['dem2points']['kind'] == 'registered-name'
    assert entries['dem2points']['research_or_candidate_spec']
    assert all(entries['dem2points']['registry_gates'].values())
    assert 'does not' in entries['dem2points']['identity_note']
    assert entries['private-research']['kind'] == 'research-name'
    assert entries['gdal']['kind'] == 'unregistered-external-or-alias'
    assert 'not the resolved lock' in report['limitations'][0]


def test_reject_duplicate_and_invalid_requirements_and_default_missing_gate_false():
    recipe = {'package': {'name': 'x', 'version': '1'}, 'build': {'string': 'r'},
              'requirements': {'run': ['gdal', 'gdal >=3']}}
    with pytest.raises(ValueError, match='Duplicate'):
        inventory(recipe, {'components': {}})
    recipe['requirements']['run'] = ['bad spec\nextra']
    with pytest.raises(ValueError, match='Unsupported'):
        inventory(recipe, {'components': {}})
    recipe['requirements']['run'] = ['x']
    report = inventory(recipe, {'components': {'x': {'release_checks': {'publishable': True}}}})
    gates = report['direct_run_requirements'][0]['registry_gates']
    assert gates['publishable'] and not gates['license_reviewed']


def test_current_recipe_retains_research_identities_and_unapproved_components():
    import json
    from pathlib import Path
    import yaml

    root = Path(__file__).resolve().parents[1]
    recipe = yaml.safe_load((root / 'research/recipes/odm-dense-research/recipe.yaml').read_text())
    registry = json.loads((root / 'recipes/components.json').read_text())
    report = inventory(recipe, registry)
    entries = {item['name']: item for item in report['direct_run_requirements']}
    assert report['research_package'] == 'odm-dense-research'
    assert entries['openmvs-dense-research']['research_or_candidate_spec']
    assert entries['odm-orthophoto']['research_or_candidate_spec']
    for name in ('dem2mesh', 'poissonrecon-odm', 'renderdem', 'mvs-texturing-odm'):
        assert not any(entries[name]['registry_gates'].values())


def test_recorded_joint_solve_is_bounded_and_not_a_retained_release():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).resolve().parents[1] / 'research/odm-dense-new-abi-solve-evidence.json').read_text())
    assert data['conclusion'] == 'success'
    replay = data['replay']
    assert replay['count'] == 443 and replay['no_binary_overlay'] and replay['no_source_overlay']
    assert replay['opensfm']['build'] == 'research_opencv413_873e7db_0'
    assert replay['openmvs']['build'] == 'research_cpucompat_873e7db_3'
    assert data['outputs']['dsm_valid'] and data['outputs']['orthophoto_sanity_passed']
    assert any('No artifacts, lock' in item for item in data['limitations'])
