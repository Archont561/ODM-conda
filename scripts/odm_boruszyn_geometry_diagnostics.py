"""Aggregate private reconstruction geometry; no per-image data or coordinates."""
import json
import math
import statistics
from pathlib import Path


def vector(value):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError('expected 3-vector')
    values = tuple(float(v) for v in value)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('nonfinite vector')
    return values


def center(shot):
    # OpenSfM camera pose maps world to camera: C = -R^T t.
    r, t = vector(shot['rotation']), vector(shot['translation'])
    angle = math.sqrt(sum(v*v for v in r))
    if angle == 0:
        return tuple(-v for v in t)
    axis = tuple(v/angle for v in r)
    cross = (axis[1]*t[2]-axis[2]*t[1], axis[2]*t[0]-axis[0]*t[2], axis[0]*t[1]-axis[1]*t[0])
    dot = sum(a*b for a, b in zip(axis, t))
    # Rodrigues using the inverse rotation (-angle).
    return tuple(-(t[i]*math.cos(angle)-cross[i]*math.sin(angle)+axis[i]*dot*(1-math.cos(angle))) for i in range(3))


def bounds(points):
    if not points:
        return None
    return [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]


def distance(a, b):
    return math.sqrt(sum((x-y)**2 for x, y in zip(a, b)))


def reconstruction_summary(reconstructions):
    if not isinstance(reconstructions, list):
        raise ValueError('expected reconstruction list')
    shots, points, cameras = [], [], []
    for component in reconstructions:
        shots.extend(center(s) for s in component.get('shots', {}).values())
        points.extend(vector(p['coordinates']) for p in component.get('points', {}).values())
        cameras.extend(component.get('cameras', {}).values())
    # Nearest camera baseline and camera-to-sparse-centroid distance are coordinate-free aggregates.
    nearest = [min(distance(a, b) for j, b in enumerate(shots) if i != j) for i, a in enumerate(shots)] if len(shots) > 1 else []
    centroid = tuple(statistics.fmean(p[i] for p in points) for i in range(3)) if points else None
    ranges = [distance(s, centroid) for s in shots] if centroid else []
    def distribution(values):
        return {'min': min(values), 'median': statistics.median(values), 'max': max(values)} if values else None
    dimensions = sorted({(c['width'], c['height']) for c in cameras if type(c.get('width')) is int and type(c.get('height')) is int})
    return {'components': len(reconstructions), 'shots': len(shots), 'points': len(points),
            'camera_models': len(cameras), 'image_dimensions': [list(x) for x in dimensions],
            'camera_center_axis_spans': bounds(shots), 'sparse_point_axis_spans': bounds(points),
            'nearest_camera_distance': distribution(nearest),
            'camera_to_sparse_centroid_distance': distribution(ranges),
            'scope': 'Coordinate-system units unverified; distributions are not alignment, accuracy or input-equivalence tests'}


def inspect(project):
    project = Path(project)
    result = {}
    for name, relative in (('sparse', 'opensfm/reconstruction.json'),
                           ('undistorted', 'opensfm/undistorted/reconstruction.json')):
        path = project / relative
        if not path.is_file():
            result[name] = {'present': False}
        else:
            try:
                result[name] = {'present': True, **reconstruction_summary(json.loads(path.read_text()))}
            except (KeyError, TypeError, ValueError, json.JSONDecodeError, OverflowError):
                result[name] = {'present': True, 'summary_invalid': True}
    scene = project/'opensfm/undistorted/openmvs/scene.mvs'
    result['openmvs_scene'] = {'present': scene.is_file(), 'bytes': scene.stat().st_size if scene.is_file() else None,
                               'scope': 'Serialized input size only, not parsed views, geometry or content equivalence'}
    images = project/'opensfm/undistorted/images'
    result['undistorted_images'] = {'directory_present': images.is_dir(),
                                    'file_count': sum(1 for p in images.iterdir() if p.is_file()) if images.is_dir() else None}
    return result
