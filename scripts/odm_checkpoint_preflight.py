#!/usr/bin/env python3
"""Validate manually annotated controls and withheld checkpoints for a research trial.

This is a consistency check, not proof of target identity, datum, coverage, or
independence of the resulting reconstructions. Never insert checkpoints into GCPs.
"""
import argparse
import json
import math
import re
from pathlib import Path

TOKEN = re.compile(r'^[A-Za-z0-9_.+-]+$')
# Pinned ODM strips compound vertical metadata through its PROJ4 conversion.
# Refuse compound and geoid-qualified headers until a validated path exists.
CRS = re.compile(r'^EPSG:[0-9]+$')


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('coordinates must be finite numbers')
    return value


def token(value):
    if not isinstance(value, str) or not TOKEN.fullmatch(value) or value in ('.', '..'):
        raise ValueError('labels, groups and image names must be safe single tokens')
    return value


def validate(manifest):
    crs = manifest.get('crs')
    if not isinstance(crs, str) or not CRS.fullmatch(crs):
        raise ValueError('supply a simple EPSG code; compound/geoid headers are not supported by pinned ODM')
    groups = manifest.get('groups')
    if not isinstance(groups, dict) or len(groups) < 2:
        raise ValueError('at least two named groups are required')
    images = {}
    group_images = {}
    for group, entries in groups.items():
        token(group)
        if not isinstance(entries, list) or not entries:
            raise ValueError('group must contain images')
        names = set()
        for entry in entries:
            name = token(entry['name'])
            if name in names:
                raise ValueError('duplicate image in group')
            w, h = entry['width'], entry['height']
            if any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in (w, h)):
                raise ValueError('image dimensions must be positive integers')
            if name in images and images[name] != (w, h):
                raise ValueError('inconsistent dimensions for shared image')
            images[name] = (w, h)
            names.add(name)
        group_images[group] = names
    targets = manifest.get('targets')
    if not isinstance(targets, list) or not targets:
        raise ValueError('targets are required')
    seen_labels, seen_positions, records = set(), set(), []
    counts = {g: {'control': 0, 'checkpoint': 0} for g in groups}
    for target in targets:
        label = token(target['label'])
        if label in seen_labels:
            raise ValueError('duplicate target label')
        seen_labels.add(label)
        role = target['role']
        if role not in ('control', 'checkpoint'):
            raise ValueError('invalid target role')
        xyz = tuple(number(target[k]) for k in ('x', 'y', 'z'))
        if xyz[:2] in seen_positions:
            raise ValueError('duplicate target position')
        seen_positions.add(xyz[:2])
        observations = target['observations']
        if not isinstance(observations, list):
            raise ValueError('observations must be a list')
        observed = set()
        for obs in observations:
            name = token(obs['image'])
            if name not in images or name in observed:
                raise ValueError('unknown or duplicate image observation')
            observed.add(name)
            px, py = number(obs['px']), number(obs['py'])
            w, h = images[name]
            if not (0 <= px < w and 0 <= py < h):
                raise ValueError('observation outside image')
            if role == 'control':
                records.append((xyz, px, py, name, label))
        for group, members in group_images.items():
            if len(observed & members) >= 2:
                counts[group][role] += 1
    for count in counts.values():
        if count['control'] < 3 or count['checkpoint'] < 1:
            raise ValueError('each group requires 3 controls and 1 withheld checkpoint, each in 2 images')
    lines = [crs] + [f'{x} {y} {z} {px} {py} {image} {label}'
                     for (x, y, z), px, py, image, label in records]
    return '\n'.join(lines) + '\n', counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('gcp_output', type=Path, help='new private ODM GCP file; must not already exist')
    args = parser.parse_args()
    content, counts = validate(json.loads(args.manifest.read_text()))
    with args.gcp_output.open('x', encoding='utf-8') as output:
        output.write(content)
    print(json.dumps({'group_target_counts': counts, 'checkpoints_emitted': 0,
                      'warning': 'simple EPSG syntax only; horizontal CRS suitability and vertical datum are not validated; manual visibility and actual holdout must be verified'}, sort_keys=True))


if __name__ == '__main__':
    main()
