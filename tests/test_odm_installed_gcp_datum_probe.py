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


def test_recorded_installed_probe_identity_and_limits():
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / 'research/odm-installed-gcp-datum-evidence.json'
    evidence = json.loads(path.read_text())
    report = evidence['installed_probe']; replay = evidence['replay']
    assert report['geoid_header_rejected'] is True
    assert report['checks']['compound_z_unchanged'] is True
    assert report['checks']['preconverted_z_preserved'] is True
    assert report['grid_sha256'] == '954b4959720955ba781a015b8001017ce0c3c0895953991fc731594d58db4af1'
    assert report['orthometric_input_m'] == report['compound_output_z_m'] == 0.021
    assert report['preconverted_output_z_m'] == pytest.approx(-24.319631771)
    assert report['compound_output_header'] == report['preconverted_output_header'] == 'WGS84 UTM 17N'
    assert replay['count'] == 437 and replay['no_source_overlay'] and replay['no_binary_overlay']
    assert replay['odm_sha256'] == '1d00839eadc247996f452f16c6e3a530d5ecc8f1d88ca51c7493f0c7f88030ff'
    assert 'not a reconstruction' in report['scope']
    assert any('WGS84' in limit for limit in evidence['limitations'])
