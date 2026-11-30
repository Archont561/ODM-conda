#!/usr/bin/env python3
"""Shortlist local Madeira Beach images by approximate horizontal GPS proximity.

Distances are a navigation aid, not evidence of target visibility or overlap.
No pixels, survey data, or reports are sent over the network.
"""
import argparse
import json
import math
import os
import subprocess
from pathlib import Path


def parse_survey(text):
    result, labels, role = [], set(), None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('#'):
            if 'Control Points' in line:
                role = 'control'
            elif 'Check Points' in line:
                role = 'checkpoint'
            continue
        if not line:
            continue
        fields = line.split()
        if role is None or len(fields) < 4:
            raise ValueError('unexpected survey row or missing control/check section')
        label = fields[0]
        if label in labels:
            raise ValueError('duplicate survey label')
        labels.add(label)
        try:
            x, y, z = (float(value) for value in fields[1:4])
        except ValueError as exc:
            raise ValueError('invalid survey coordinate') from exc
        if not all(map(math.isfinite, (x, y, z))):
            raise ValueError('nonfinite survey coordinate')
        result.append({'label': label, 'role': role, 'x': x, 'y': y, 'z': z})
    if not result:
        raise ValueError('survey contains no targets')
    return result


def gps_positions(records, transform):
    positions, skipped, names = [], 0, set()
    for record in records:
        name = Path(record['SourceFile']).name
        if name in names:
            raise ValueError('duplicate image basename')
        names.add(name)
        lat, lon = record.get('GPSLatitude'), record.get('GPSLongitude')
        width, height = record.get('ImageWidth'), record.get('ImageHeight')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
               for v in (lat, lon, width, height)) or not (-90 <= lat <= 90 and -180 <= lon <= 180) or width <= 0 or height <= 0:
            skipped += 1
            continue
        positions.append({'image': name, 'latitude': lat, 'longitude': lon,
                          'width': width, 'height': height})
    transformed = transform([(p['longitude'], p['latitude']) for p in positions])
    if len(transformed) != len(positions):
        raise ValueError('coordinate transform returned the wrong number of points')
    for item, xy in zip(positions, transformed):
        if len(xy) != 2 or not all(math.isfinite(v) for v in xy):
            raise ValueError('nonfinite transformed GPS position')
        item['x'], item['y'] = xy
    return positions, skipped


def shortlist(survey, images, checkpoint_label, radius, control_radius):
    if not all(math.isfinite(v) and v > 0 for v in (radius, control_radius)):
        raise ValueError('radii must be finite and positive')
    candidates = [p for p in survey if p['label'] == checkpoint_label and p['role'] == 'checkpoint']
    if len(candidates) != 1:
        raise ValueError('checkpoint label must identify one survey checkpoint')
    check = candidates[0]
    def distance(p, q):
        return math.hypot(p['x'] - q['x'], p['y'] - q['y'])
    def nearby_images(target):
        return sorted(({'image': p['image'], 'width': p['width'], 'height': p['height'],
                        'distance_m': round(distance(target, p), 2)}
                       for p in images if distance(target, p) <= radius),
                      key=lambda p: (p['distance_m'], p['image']))
    controls = [p for p in survey if p['role'] == 'control' and distance(check, p) <= control_radius]
    controls.sort(key=lambda p: (distance(check, p), p['label']))
    return {'checkpoint': {'survey': check, 'images': nearby_images(check)},
            'nearby_controls': [{'survey': p, 'distance_to_checkpoint_m': round(distance(check, p), 2),
                                 'images': nearby_images(p)} for p in controls],
            'warning': 'Horizontal GPS proximity is not visibility, overlap, pixel annotation, or absolute vertical datum validation.'}


def run_local(survey_path, image_dir, label, radius, control_radius):
    if not image_dir.is_dir():
        raise ValueError('image directory not found')
    survey = parse_survey(survey_path.read_text(encoding='utf-8-sig'))
    cmd = ['exiftool', '-json', '-n', '-GPSLatitude', '-GPSLongitude', '-ImageWidth', '-ImageHeight',
           '-ext', 'jpg', '-ext', 'jpeg', str(image_dir)]
    completed = subprocess.run(cmd, check=True, capture_output=True, text=True)
    records = json.loads(completed.stdout)
    if not isinstance(records, list) or not records:
        raise ValueError('no JPEG metadata found')
    def transform(points):
        if not points:
            return []
        env = os.environ.copy()
        env['PROJ_NETWORK'] = 'OFF'
        data = ''.join(f'{lon:.12f} {lat:.12f}\n' for lon, lat in points)
        result = subprocess.run(['gdaltransform', '-s_srs', 'EPSG:4326', '-t_srs', 'EPSG:6346'],
                                input=data, capture_output=True, text=True, check=True, env=env)
        rows = [line.split() for line in result.stdout.splitlines()]
        if any(len(row) < 2 for row in rows):
            raise ValueError('unexpected gdaltransform output')
        return [(float(row[0]), float(row[1])) for row in rows]
    images, skipped = gps_positions(records, transform)
    if not images:
        raise ValueError('no images with usable horizontal GPS and dimensions')
    result = shortlist(survey, images, label, radius, control_radius)
    result.update({'survey_horizontal_crs': 'EPSG:6346', 'image_horizontal_crs': 'EPSG:4326',
                   'survey_vertical_datum_assumption': 'NAVD88 (GEOID12B; not validated or transformed)',
                   'image_altitudes_used': False, 'gps_images': len(images), 'skipped_images': skipped,
                   'radius_m': radius, 'control_radius_m': control_radius})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path, help='local 20170816_GCPs.txt')
    parser.add_argument('images', type=Path, help='local directory of extracted matching JPEGs')
    parser.add_argument('checkpoint', help='label of a surveyed check point')
    parser.add_argument('output', type=Path, help='new private JSON report, not uploaded')
    parser.add_argument('--radius', type=float, default=60, help='camera-to-target threshold, metres')
    parser.add_argument('--control-radius', type=float, default=100, help='control-to-checkpoint threshold, metres')
    args = parser.parse_args()
    report = run_local(args.survey, args.images, args.checkpoint, args.radius, args.control_radius)
    fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(f'Wrote private proximity report: {args.output}. Verify every target visually.')


if __name__ == '__main__':
    main()
