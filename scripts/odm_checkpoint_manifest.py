#!/usr/bin/env python3
"""Create a private starter annotation manifest from a GPS proximity shortlist.

Image groups must be chosen explicitly. Proximity is not visibility or coverage.
"""
import argparse
import json
import os
from pathlib import Path
from odm_checkpoint_preflight import CRS, number, token


def make_manifest(report, groups, crs):
    if not isinstance(crs, str) or not CRS.fullmatch(crs):
        raise ValueError('supply a simple ODM EPSG code; compound/geoid headers are not supported')
    if not isinstance(groups, dict) or len(groups) < 2:
        raise ValueError('select at least two image groups')
    selected = [report['checkpoint'], *report['nearby_controls']]
    if len(selected) < 4:
        raise ValueError('shortlist requires a checkpoint and at least three controls')
    images, targets, labels, positions = {}, [], set(), set()
    for i, item in enumerate(selected):
        point = item['survey']
        role = 'checkpoint' if i == 0 else 'control'
        if point['role'] != role:
            raise ValueError('unexpected target role')
        label = token(point['label'])
        xyz = tuple(number(point[k]) for k in ('x', 'y', 'z'))
        if label in labels or xyz[:2] in positions:
            raise ValueError('duplicate target label or position')
        labels.add(label); positions.add(xyz[:2])
        targets.append({'label': label, 'role': role, 'x': xyz[0], 'y': xyz[1], 'z': xyz[2], 'observations': []})
        for image in item['images']:
            name = token(image['image'])
            if not name.lower().endswith(('.jpg', '.jpeg')):
                raise ValueError('only JPEGs supported')
            w, h = image['width'], image['height']
            if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in (w, h)):
                raise ValueError('invalid image dimensions')
            entry = {'name': name, 'width': w, 'height': h}
            if name in images and images[name] != entry:
                raise ValueError('inconsistent image dimensions')
            images[name] = entry
    result_groups = {}
    for group, names in groups.items():
        token(group)
        if not isinstance(names, list) or len(names) < 2 or len(names) != len(set(names)):
            raise ValueError('each group needs at least two distinct image names')
        if any(not isinstance(name, str) or name not in images for name in names):
            raise ValueError('group names must occur in the shortlist')
        result_groups[group] = [images[name].copy() for name in names]
    return {'crs': crs, 'groups': result_groups, 'targets': targets}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shortlist', type=Path)
    parser.add_argument('groups', type=Path, help='private JSON mapping group names to selected image name arrays')
    parser.add_argument('output', type=Path, help='new private JSON manifest')
    parser.add_argument('--crs', required=True, help='simple ODM EPSG code; horizontal CRS and vertical datum are not validated')
    args = parser.parse_args()
    manifest = make_manifest(json.loads(args.shortlist.read_text()), json.loads(args.groups.read_text()), args.crs)
    fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(f'Created private starter manifest: {args.output}. No pixel observations have been verified.')


if __name__ == '__main__':
    main()
