import math
import pytest
from odm_installed_gcp_datum_probe import evaluate, verify_grid


def test_synthetic_datum_checks_distinguish_preservation_from_accuracy():
    result = evaluate(.021, -24.319631771, .021, -24.319631771)
    assert result['compound_z_unchanged']
    assert result['preconverted_z_preserved']
    assert result['explicit_grid_shift_m'] == pytest.approx(-24.340631771)
    assert not evaluate(.021, -24.319631771, 0, 0)['preconverted_z_preserved']
    with pytest.raises(ValueError, match='nonfinite'):
        evaluate(.021, math.nan, 0, 0)


def test_grid_is_checked_before_installed_probe(tmp_path):
    f = tmp_path / 'grid.tif'; f.write_bytes(b'not the approved grid')
    with pytest.raises(ValueError, match='unexpected GEOID12B grid'):
        verify_grid(f)
