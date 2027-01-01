#!/usr/bin/env python3
"""Aggregate target-image feature and pair-match positions into a 3x3 grid."""
import json
import math
import sys
from pathlib import Path


def grid(points, width: int, height: int) -> dict:
    if width <= 0 or height <= 0:
        raise ValueError('Invalid image size')
    counts = [[0, 0, 0] for _ in range(3)]
    outside = 0
    size = max(width, height)
    for point in points:
        x = (float(point[0])*size - 0.5 + width/2)/width
        y = (float(point[1])*size - 0.5 + height/2)/height
        if not math.isfinite(x) or not math.isfinite(y) or not (0 <= x < 1 and 0 <= y < 1):
            outside += 1
        else:
            counts[int(y*3)][int(x*3)] += 1
    return {'grid_top_to_bottom': counts, 'outside_image': outside,
            'total': sum(sum(row) for row in counts) + outside}


def main() -> None:
    from opensfm.dataset import DataSet
    root, image, output = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    data = DataSet(str(root))
    exif = data.load_exif(image)
    width, height = exif['width'], exif['height']
    points = data.load_features(image).points
    pairs = {}
    for peer in sorted(data.images()):
        if peer == image:
            continue
        matches = data.find_matches(image, peer)
        if len(matches):
            indices = [int(pair[0]) for pair in matches]
            if any(index < 0 or index >= len(points) for index in indices):
                raise ValueError('Match refers to unknown target feature')
            pairs[peer] = grid([points[index] for index in indices], width, height)
    manager = data.load_tracks_manager()
    observations = manager.get_shot_observations(image)
    result = {'image': image, 'all_features': grid(points, width, height),
              'tracked_features': grid([observation.point for observation in observations.values()], width, height),
              'nonempty_pair_matches': pairs,
              'scope': '3x3 image-grid counts of detected features, track observations and saved nonempty pair matches; not proof of match correctness, overlap or cause'}
    output.write_text(json.dumps(result, sort_keys=True), encoding='utf-8')


if __name__ == '__main__':
    main()
