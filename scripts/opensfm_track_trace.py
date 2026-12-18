#!/usr/bin/env python3
"""Trace an image's observations into final reconstructed components, without pixels."""
import json
import sys
from collections import Counter
from pathlib import Path


def summarize_tracks(image: str, observations: dict, models: list[dict]) -> dict:
    peers = Counter()
    length_histogram = Counter()
    model_reports = []
    for track in observations.values():
        if image not in track:
            raise ValueError('Track does not contain target image')
        length_histogram[str(len(track))] += 1
        peers.update(set(track) - {image})
    for model in models:
        shots, points = set(model['shots']), set(model['points'])
        histogram = Counter(str(len(set(track) & shots)) for track in observations.values())
        eligible = {track for track, shots_seen in observations.items() if len(set(shots_seen) & shots) >= 2}
        existing = set(observations) & points
        model_reports.append({'model_shots': len(shots), 'model_points': len(points),
                              'registered_view_count_histogram': dict(sorted(histogram.items())),
                              'tracks_with_at_least_two_registered_views': len(eligible),
                              'already_triangulated_target_tracks': len(existing),
                              'eligible_but_not_in_model': len(eligible - points)})
    return {'target_track_count': len(observations), 'track_length_histogram': dict(sorted(length_histogram.items())),
            'coobserving_images': dict(sorted(peers.items())), 'models': model_reports}


def main() -> None:
    from opensfm.dataset import DataSet
    from opensfm.reconstruction import TrackHandlerTrackManager, TrackTriangulator
    root, target, output = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    data = DataSet(str(root))
    manager = data.load_tracks_manager()
    target_tracks = manager.get_shot_observations(target)
    tracks = {track: sorted(manager.get_track_observations(track)) for track in target_tracks}
    models = data.load_reconstruction()
    result = summarize_tracks(target, tracks, [{'shots': list(model.shots), 'points': list(model.points)} for model in models])
    for model, report in zip(models, result['models']):
        if data.config['triangulation_type'] != 'FULL':
            raise ValueError('Probe requires the FULL triangulation mode')
        missing = [track for track, images in tracks.items() if track not in model.points and len(set(images) & set(model.shots)) >= 2]
        triangulator = TrackTriangulator(model, TrackHandlerTrackManager(manager, model))
        for track in missing:
            triangulator.triangulate(track, data.config['triangulation_threshold'],
                                     data.config['triangulation_min_ray_angle'],
                                     data.config['triangulation_refinement_iterations'])
        report['posthoc_triangulation_probe_succeeded'] = sum(track in model.points for track in missing)
        report['posthoc_triangulation_probe_failed'] = sum(track not in model.points for track in missing)
    result.update({'image': target, 'triangulation_type': data.config['triangulation_type'],
                   'triangulation_threshold': data.config['triangulation_threshold'],
                   'triangulation_min_ray_angle': data.config['triangulation_min_ray_angle'],
                   'scope': 'Post-hoc FULL triangulation using final model poses; not a record of historical rejection or a cause-specific failure diagnostic.'})
    output.write_text(json.dumps(result, sort_keys=True), encoding='utf-8')


if __name__ == '__main__':
    main()
