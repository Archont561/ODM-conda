#!/usr/bin/env python3
"""Prepare private single-scene controls while withholding check points.

Checks internal consistency only; cannot prove survey identity, independent
roles, visibility, CRS compatibility, vertical datum handling or accuracy.
This does not execute ODM, convert coordinates or validate a footprint.
"""
import argparse
import json
from pathlib import Path

from odm_checkpoint_preflight import CRS, number, token


def validate(data):
    if not isinstance(data, dict): raise ValueError('Expected manifest object')
    crs = data.get('horizontal_crs')
    if not isinstance(crs,str) or not CRS.fullmatch(crs): raise ValueError('Expected simple horizontal EPSG code')
    vertical = data.get('vertical_reference')
    if not isinstance(vertical,str) or not vertical.strip() or len(vertical)>200:
        raise ValueError('Explicit vertical reference required')
    if data.get('coordinate_units') != 'metres': raise ValueError('Coordinates must be declared in metres')
    images = data.get('images')
    if not isinstance(images,list) or not images: raise ValueError('Images required')
    image_sizes = {}
    for image in images:
        if not isinstance(image,dict): raise ValueError('Invalid image record')
        name = token(image.get('name'))
        if name in image_sizes: raise ValueError('Duplicate image name')
        w,h = image.get('width'),image.get('height')
        if any(type(n) is not int or n <= 0 for n in (w,h)): raise ValueError('Invalid image dimensions')
        image_sizes[name]=(w,h)
    points = data.get('points')
    if not isinstance(points,list) or not points: raise ValueError('Points required')
    seen_labels, seen_xy = set(),set()
    counts={'control':0,'checkpoint':0}; rows=[]
    for point in points:
        if not isinstance(point,dict): raise ValueError('Invalid point record')
        label=token(point.get('label')); role=point.get('role')
        if label in seen_labels or role not in counts: raise ValueError('Duplicate label or invalid role')
        seen_labels.add(label)
        xyz=tuple(number(point.get(k)) for k in ('x','y','z'))
        if xyz[:2] in seen_xy: raise ValueError('Duplicate point position')
        seen_xy.add(xyz[:2]); counts[role]+=1
        observations=point.get('observations',[])
        if not isinstance(observations,list): raise ValueError('Observations must be a list')
        seen_images=set()
        for obs in observations:
            if not isinstance(obs,dict): raise ValueError('Invalid observation')
            image=token(obs.get('image'))
            if image not in image_sizes or image in seen_images: raise ValueError('Unknown or duplicate observed image')
            seen_images.add(image)
            px,py=number(obs.get('px')),number(obs.get('py'))
            w,h=image_sizes[image]
            if not (0 <= px < w and 0 <= py < h): raise ValueError('Observation outside image')
            if role == 'control': rows.append((*xyz,px,py,image,label))
        if role == 'control' and len(seen_images)<2: raise ValueError('Control requires at least two image observations')
    if counts['control']<3 or counts['checkpoint']<1: raise ValueError('At least three controls and one checkpoint required')
    output = '\n'.join([crs]+[' '.join(str(v) for v in row) for row in rows])+'\n'
    return output, {'images':len(image_sizes), 'controls':counts['control'], 'checkpoints_withheld':counts['checkpoint'],
                    'control_observations':len(rows), 'checkpoint_rows_written':0,
                    'warning':'Internal consistency only; verify real holdout, target identity, datum, registration and independent ROI.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('controls_output',type=Path)
    args=p.parse_args()
    text,report=validate(json.loads(args.manifest.read_text()))
    with args.controls_output.open('x',encoding='utf-8') as stream: stream.write(text)
    print(json.dumps(report,sort_keys=True))


if __name__ == '__main__': main()
