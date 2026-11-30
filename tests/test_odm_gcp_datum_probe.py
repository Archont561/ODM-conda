import json
from pathlib import Path
import pytest
from odm_gcp_datum_probe import GRID_SHA256, LOCATION_SHA256, probe


def test_probe_rejects_mismatched_source_before_loading_any_dependencies(tmp_path):
    source = tmp_path / 'source'; (source / 'opendm').mkdir(parents=True)
    (source / 'opendm' / 'location.py').write_text('not the pinned ODM source')
    grid = tmp_path / 'proj'; grid.mkdir(); (grid / 'us_noaa_g2012bu0.tif').write_bytes(b'not the verified grid')
    with pytest.raises(ValueError, match='checksum'):
        probe(source, grid, tmp_path)


def test_recorded_probe_has_explicit_scope_and_distinct_height_paths():
    path = Path(__file__).resolve().parents[1] / 'research/odm-gcp-datum-probe-evidence.json'
    data = json.loads(path.read_text())
    assert data['source_location_sha256'] == LOCATION_SHA256
    assert data['grid_sha256'] == GRID_SHA256
    assert data['single_epsg_import'] == 'EPSG'
    assert data['compound_import'] == 'PROJ4'
    assert data['geoid_qualified_header_rejected'] is True
    assert data['horizontal_output_z_m'] == data['compound_proj4_output_z_m'] == 0.021
    assert abs(data['explicit_geoid_output_z_m'] - data['horizontal_output_z_m']) > 1
    assert abs(data['explicit_geoid_output_z_m'] - 0.021 - data['nearest_geoid_grid_value_m']) < .1
    assert data['explicit_roundtrip_max_error_m'] < .001
    assert 'not installed ODM or full pipeline' in data['scope']
