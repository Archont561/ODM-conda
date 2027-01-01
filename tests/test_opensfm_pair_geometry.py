from opensfm_pair_geometry import inlier_count


def test_inlier_count_handles_missing_and_binary_masks():
    assert inlier_count(None) == 0
    assert inlier_count([0, 1, 1, 0]) == 2
