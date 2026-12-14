#!/usr/bin/env python3
"""Summarize local OpenSfM match/reconstruction metadata without images or coordinates."""
import json
import sys
from itertools import combinations
from pathlib import Path


def analyze(images: list[str], components: list[dict], features: dict[str, int], pairs: dict[tuple[str, str], int]) -> dict:
    image_set = set(images)
    if len(image_set) != len(images) or set(features) != image_set:
        raise ValueError('Inconsistent image or feature inventory')
    memberships = {image: set() for image in images}
    for number, component in enumerate(components):
        for image in component['shots']:
            if image not in memberships:
                raise ValueError('Unknown reconstructed image')
            memberships[image].add(number)
    adjacent = {image: set() for image in images}
    attempted = positive = 0
    cross = []
    for (a, b), count in pairs.items():
        if a not in image_set or b not in image_set or a == b or count < 0:
            raise ValueError('Invalid match pair')
        attempted += 1
        if count:
            positive += 1
            adjacent[a].add(b)
            adjacent[b].add(a)
            if memberships[a] and memberships[b] and not memberships[a].intersection(memberships[b]):
                cross.append([a, b, count])
    unseen = set(images)
    graph = []
    while unseen:
        seed = min(unseen)
        found = {seed}
        queue = [seed]
        unseen.remove(seed)
        while queue:
            for neighbor in adjacent[queue.pop()] & unseen:
                unseen.remove(neighbor)
                found.add(neighbor)
                queue.append(neighbor)
        graph.append(sorted(found))
    unregistered = sorted(image for image in images if not memberships[image])
    return {'images': len(images), 'attempted_pairs': attempted,
            'possible_pairs': len(list(combinations(images, 2))), 'nonempty_pairs': positive,
            'match_graph_components': graph,
            'reconstruction_components': [sorted(c['shots']) for c in components],
            'unregistered': unregistered,
            'unregistered_feature_counts': {x: features[x] for x in unregistered},
            'unregistered_nonempty_pair_counts': {x: len(adjacent[x]) for x in unregistered},
            'cross_reconstruction_nonempty_pairs': sorted(cross),
            'features_min': min(features.values()), 'features_max': max(features.values())}


def main() -> None:
    from opensfm.dataset import DataSet
    root = Path(sys.argv[1])
    data = DataSet(str(root))
    images = sorted(data.images())
    reconstructions = json.loads((root/'reconstruction.json').read_text())
    features = {image: len(data.load_features(image).points) for image in images}
    pairs = {}
    for image in images:
        if data.matches_exists(image):
            for other, matches in data.load_matches(image).items():
                key = tuple(sorted((image, other)))
                if key in pairs:
                    raise ValueError('Unexpected duplicate match record')
                pairs[key] = len(matches)
    report = analyze(images, reconstructions, features, pairs)
    print(json.dumps(report, sort_keys=True, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
