#!/usr/bin/env python3
"""Calculate bounded 2D geometric summaries for saved OpenSfM pair matches."""
import json
import sys
from pathlib import Path


def inlier_count(mask) -> int:
    return sum(bool(value) for value in mask) if mask is not None else 0


def main() -> None:
    import cv2
    import numpy as np
    from opensfm.dataset import DataSet
    from opensfm.features import denormalized_image_coordinates
    root, image, output = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    data = DataSet(str(root))
    exif = data.load_exif(image)
    features = data.load_features(image).points
    cv2.setRNGSeed(2026)
    results = {}
    for peer in ('IMG_0454.jpg', 'IMG_0456.jpg'):
        matches = data.find_matches(image, peer)
        if len(matches) < 8:
            results[peer] = {'saved_matches': len(matches), 'geometric_test': 'not_enough_matches'}
            continue
        other = data.load_features(peer).points
        peer_exif = data.load_exif(peer)
        image_size = (exif['width'], exif['height'])
        peer_size = (peer_exif['width'], peer_exif['height'])
        if min(*image_size, *peer_size) <= 0:
            raise ValueError('Invalid image dimensions')
        left = denormalized_image_coordinates(features[matches[:, 0], :2], *image_size)
        right = denormalized_image_coordinates(other[matches[:, 1], :2], *peer_size)
        # Fit at a common max dimension, so thresholds are comparable to the
        # feature-processing size and don't depend on original image resolution.
        left = (left * (1024/max(image_size))).astype(np.float32)
        right = (right * (1024/max(peer_size))).astype(np.float32)
        h, hmask = cv2.findHomography(left, right, cv2.RANSAC, 3.0, maxIters=4000, confidence=0.995)
        f, fmask = cv2.findFundamentalMat(left, right, cv2.FM_RANSAC, 1.5, 0.995)
        valid_h = h is not None and hmask is not None
        hbool = hmask.ravel().astype(bool) if valid_h else np.zeros(len(matches), dtype=bool)
        points = left[hbool]
        area = float(cv2.contourArea(cv2.convexHull(points))) if len(points) >= 3 else 0.0
        canvas_area = (image_size[0] * 1024/max(image_size)) * (image_size[1] * 1024/max(image_size))
        results[peer] = {'saved_matches': len(matches), 'homography_fit_returned': bool(valid_h),
                         'homography_inliers': inlier_count(hbool),
                         'homography_inlier_hull_fraction_target': round(area/canvas_area, 5),
                         'fundamental_fit_returned': bool(f is not None and fmask is not None),
                         'fundamental_inliers': inlier_count(fmask.ravel()) if fmask is not None else 0}
    record = {'image': image, 'pairs': results, 'opencv_version': cv2.__version__,
              'thresholds': {'normalization_max_dimension_px': 1024, 'homography_ransac_px': 3.0,
                             'fundamental_ransac_px': 1.5},
              'scope': '2D RANSAC diagnostics on saved matches, not proof of physical correspondence, 3D validity, accuracy or independent ground truth.'}
    output.write_text(json.dumps(record, sort_keys=True), encoding='utf-8')


if __name__ == '__main__':
    main()
