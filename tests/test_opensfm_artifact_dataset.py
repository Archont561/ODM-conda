import json
import pytest
from common import ScaffoldError
from run_opensfm_artifact_dataset import summarize


def test_summary_requires_nonempty_sparse_reconstruction(tmp_path):
    path = tmp_path/'reconstruction.json'
    path.write_text(json.dumps([{'shots': {'a': {}, 'b': {}}, 'points': {'p': {}}}]))
    assert summarize(path) == {'reconstructions': 1, 'largest_shot_count': 2, 'component_shot_counts': [2], 'registered_unique_images': 2, 'point_count': 1}
    path.write_text(json.dumps([{'shots': {'a': {}}, 'points': {}}]))
    with pytest.raises(ScaffoldError, match='fewer than two'):
        summarize(path)
