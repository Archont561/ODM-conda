#!/usr/bin/env python3
"""Inspect one image's final-model track overlap and probe resection privately."""
import json
import sys
from collections import Counter
from pathlib import Path


def summarize_report(report: dict, image: str) -> dict:
    attempts = report.get('reconstructions', [])
    decisions = Counter()
    selected = []
    for attempt in attempts:
        bootstrap = attempt.get('bootstrap', {})
        two_view = bootstrap.get('two_view_reconstruction', {})
        decision = bootstrap.get('decision') or two_view.get('decision') or 'unreported'
        decisions[decision] += 1
        pair = bootstrap.get('image_pair', [])
        if image in pair:
            selected.append({'image_pair': pair, 'common_tracks': bootstrap.get('common_tracks'),
                             'decision': decision, 'two_view': two_view})
    return {'candidate_pairs': report.get('num_candidate_image_pairs'),
            'bootstrap_attempts': len(attempts), 'bootstrap_decisions': dict(decisions),
            'bootstrap_attempts_with_image': selected,
            'not_reconstructed_images': sorted(report.get('not_reconstructed_images', [])),
            'note': 'Failed resection attempts are not recorded by the incremental grow report.'}


def main() -> None:
    from opensfm.dataset import DataSet
    from opensfm.reconstruction import resect
    root, image, output = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    data = DataSet(str(root))
    manager = data.load_tracks_manager()
    observations = manager.get_shot_observations(image)
    track_ids = set(observations)
    exifs = {name: data.load_exif(name) for name in data.images()}
    image_exif = exifs[image]
    result = {'image': image, 'track_observations': len(track_ids),
              'exif': {key: image_exif.get(key) for key in ('camera', 'width', 'height', 'orientation', 'focal_ratio')},
              'camera_ids': sorted({str(exif.get('camera')) for exif in exifs.values()}),
              'resection_threshold': data.config['resection_threshold'],
              'resection_min_inliers': data.config['resection_min_inliers'],
              'components': []}
    for model in data.load_reconstruction():
        point_ids = set(model.points)
        common = len(track_ids & point_ids)
        component = {'shots': len(model.shots), 'points': len(point_ids), 'common_3d_tracks': common}
        if image in model.shots:
            component['already_registered'] = True
        else:
            accepted, _, details = resect(data, manager, model, image,
                                          data.config['resection_threshold'], data.config['resection_min_inliers'])
            component.update({'posthoc_resection_accepted': bool(accepted), 'posthoc_resection': details})
        result['components'].append(component)
    result['reconstruction_report'] = summarize_report(json.loads((root/'reports/reconstruction.json').read_text()), image)
    result['scope'] = 'Post-hoc on final models, not replay of failed incremental resection attempts; no positional accuracy claim.'
    output.write_text(json.dumps(result, sort_keys=True), encoding='utf-8')


if __name__ == '__main__':
    main()
