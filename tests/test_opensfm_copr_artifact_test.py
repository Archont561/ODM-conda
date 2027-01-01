import pytest
from common import ScaffoldError
from run_opensfm_copr_artifact_test import select_images


def test_select_images_requires_exact_safe_tree():
    names = [f'images/IMG_{x:04d}.jpg' for x in range(41)]
    assert select_images('\n'.join(reversed(names))) == names
    with pytest.raises(ScaffoldError):
        select_images('\n'.join(names[:-1]))
    with pytest.raises(ScaffoldError):
        select_images('\n'.join(names[:-1] + ['images/../../evil.jpg']))
