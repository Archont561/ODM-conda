#!/usr/bin/env python3
"""Inventory direct research inputs against the component registry, not release approval.

This deliberately does not solve dependencies, inspect installed binaries, establish
license rights, or change any publication gate. A registered name alone is not a
review of a research build of that component.
"""
import argparse
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
GATES = ('publishable', 'license_reviewed', 'source_completeness_reviewed', 'native_validation_passed')


def inventory(recipe, registry):
    package = recipe['package']['name']
    specs = recipe['requirements']['run']
    components = registry['components']
    result = []
    seen = set()
    for spec in specs:
        if not isinstance(spec, str) or not (match := re.fullmatch(r'\s*([a-zA-Z0-9_.-]+)(?:\s+.*)?', spec)):
            raise ValueError('Unsupported direct dependency declaration')
        name = match.group(1)
        if name in seen:
            raise ValueError(f'Duplicate direct dependency: {name}')
        seen.add(name)
        component = components.get(name)
        is_research = bool(re.search(r'(?i)(research|candidate)', spec))
        entry = {'name': name, 'run_spec': spec,
                 'kind': 'registered-name' if component else ('research-name' if is_research else 'unregistered-external-or-alias'),
                 'research_or_candidate_spec': is_research}
        if component:
            checks = component.get('release_checks', {})
            entry['registry_version'] = component.get('version')
            entry['registry_build_number'] = component.get('build_number')
            entry['registry_gates'] = {gate: checks.get(gate) is True for gate in GATES}
            entry['identity_note'] = ('Registry gates concern the registered candidate; the direct spec alone does not '
                                      'establish the exact solved build or transfer approval to a research variant.')
        result.append(entry)
    return {'schema_version': 1, 'research_package': package,
            'research_version': recipe['package']['version'],
            'research_build_string': recipe['build']['string'],
            'direct_run_requirements': result,
            'limitations': ['Static direct declarations only; not the resolved lock or transitive package inventory.',
                            'Registered name or true gate does not approve a different package build.',
                            'Unregistered names include both external dependencies and private research aliases.',
                            'This inventory neither determines license rights nor approves publication.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recipe', type=Path, default=ROOT/'research/recipes/odm-dense-research/recipe.yaml')
    parser.add_argument('--registry', type=Path, default=ROOT/'recipes/components.json')
    args = parser.parse_args()
    print(json.dumps(inventory(yaml.safe_load(args.recipe.read_text()), json.loads(args.registry.read_text())), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
