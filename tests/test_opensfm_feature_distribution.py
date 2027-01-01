import pytest
from opensfm_feature_distribution import grid


def test_grid_uses_opensfm_normalization_and_counts_outside():
    # For a 400x300 image, its centre is near normalized (0, 0).
    result = grid([(0, 0), (-.49, -.36), (.49, .36), (2, 2)], 400, 300)
    assert result == {'grid_top_to_bottom': [[1, 0, 0], [0, 1, 0], [0, 0, 1]], 'outside_image': 1, 'total': 4}
    with pytest.raises(ValueError):
        grid([], 0, 300)
