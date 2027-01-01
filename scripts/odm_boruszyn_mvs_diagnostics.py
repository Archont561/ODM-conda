"""Aggregate-only OpenMVS interface and depth-map inspection; private inputs stay local."""
import contextlib
import io
import json
import math
import statistics
import sys
from pathlib import Path


def distribution(values):
    return {'min': min(values), 'median': statistics.median(values), 'max': max(values)} if values else None


def summarize_scene(scene):
    if not isinstance(scene, dict):
        raise ValueError('unreadable scene')
    images, vertices = scene['images'], scene['vertices']
    lengths = [len(v['views']) for v in vertices]
    counts = {}
    for vertex in vertices:
        for view in vertex['views']:
            ident = view['image_id']
            counts[ident] = counts.get(ident, 0) + 1
    # Vertex view imageID indexes the scene images array; Image.id is an external ID.
    observed_ids = set(range(len(images)))
    per_view = [counts.get(i, 0) for i in observed_ids]
    return {'image_count': len(images), 'vertex_count': len(vertices),
            'vertex_view_count': distribution(lengths), 'vertices_with_two_or_more_views': sum(n >= 2 for n in lengths),
            'observations_total': sum(lengths), 'observations_per_image': distribution(per_view),
            'images_without_observations': sum(n == 0 for n in per_view),
            'unknown_view_ids_count': len(set(counts)-observed_ids)}


def summarize_depthmaps(paths, load, np):
    fractions, neighbors, sizes = [], [], set()
    unreadable = nonfinite = zero = positive = negative = total = 0
    for path in paths:
        try:
            # The upstream parser can print a filename on error. Discard it locally.
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                data = load(str(path))
            if not isinstance(data, dict):
                raise ValueError('unreadable')
            arr = data['depth_map']
            finite = np.isfinite(arr)
            npositive = int(np.count_nonzero(finite & (arr > 0)))
            nnegative = int(np.count_nonzero(finite & (arr < 0)))
            nzero = int(np.count_nonzero(finite & (arr == 0)))
            nbad = int(arr.size - np.count_nonzero(finite))
            total += int(arr.size); positive += npositive; negative += nnegative; zero += nzero; nonfinite += nbad
            fractions.append(npositive / arr.size)
            neighbors.append(len(data['neighbor_view_ids']))
            sizes.add((int(data['depth_width']), int(data['depth_height'])))
        except (KeyError, TypeError, ValueError, OSError, EOFError, UnicodeError, OverflowError, IndexError):
            unreadable += 1
    return {'files': len(paths), 'readable': len(fractions), 'unreadable': unreadable,
            'dimensions': [list(s) for s in sorted(sizes)], 'total_pixels': total,
            'positive_finite_pixels': positive, 'zero_pixels': zero, 'negative_pixels': negative,
            'nonfinite_pixels': nonfinite, 'positive_fraction_over_readable_pixels': positive/total if total else None,
            'per_map_positive_fraction': distribution(fractions), 'neighbor_views_per_map': distribution(neighbors),
            'scope': 'Positive depth is not necessarily a valid fused point; missing maps are not automatically zero maps.'}


def inspect(project, mvsutils, np):
    scene_path = project/'opensfm/undistorted/openmvs/scene.mvs'
    report = {'scene': {'present': scene_path.is_file()}}
    if scene_path.is_file():
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                data = mvsutils.loadMVSInterface(str(scene_path))
            report['scene'].update(summarize_scene(data))
            report['scene']['parsed'] = True
        except (KeyError, TypeError, ValueError, OSError, EOFError, UnicodeError, OverflowError, IndexError):
            report['scene']['parsed'] = False
    folder = project/'opensfm/undistorted/openmvs/depthmaps'
    paths = list(folder.glob('*.dmap')) if folder.is_dir() else []
    report['depthmaps'] = {'directory_present': folder.is_dir(), **summarize_depthmaps(paths, mvsutils.loadDMAP, np)}
    return report


def main():
    # Verified upstream parser is staged privately by the trial runner.
    import numpy as np
    sys.path.insert(0, sys.argv[2])
    import MvsUtils
    result = inspect(Path(sys.argv[1]), MvsUtils, np)
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
