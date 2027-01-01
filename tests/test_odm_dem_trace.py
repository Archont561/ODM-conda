import hashlib
import json

import pytest

import odm_dem_trace_instrument as instrument
import odm_dem_trace_runtime as runtime
from common import ScaffoldError


class Array:
    def __init__(self, rows):
        self.shape = (len(rows), len(rows[0]))
        self.flat = [v for row in rows for v in row]


class Band:
    def __init__(self, values, mask):
        self.values, self.mask = values, mask
    def GetMaskBand(self):
        return Band(self.mask, self.mask)
    def ReadAsArray(self, x, y, width, height):
        return Array([r[x:x+width] for r in self.values[y:y+height]])


class Raster:
    RasterXSize, RasterYSize, RasterCount = 2, 2, 1
    def GetRasterBand(self, _):
        return Band([[2., 4.], [float('nan'), 4.]], [[1, 1], [1, 0]])


def test_scan_reports_mask_nonfinite_and_constant():
    result = runtime.scan(Raster())
    assert (result['valid'], result['masked'], result['nonfinite']) == (2, 1, 1)
    assert (result['minimum'], result['maximum'], result['constant']) == (2, 4, False)
    raster = Raster(); raster.RasterXSize = runtime.MAX_PIXELS + 1
    assert runtime.scan(raster)['scan_skipped']


def test_runtime_and_parser_only_allow_aggregate_fields(monkeypatch, capsys):
    monkeypatch.setattr(runtime, 'raster_summary', lambda _: runtime.scan(Raster()))
    runtime.trace_raster('before_smoothing', '/private')
    runtime.trace_tiles([{'filename': '/private', 'radius': .03}])
    text = capsys.readouterr().out
    assert '/private' not in text
    records = instrument.parse_trace(text)
    assert records[0]['summary']['valid'] == 2
    assert records[1]['groups'][0]['tiles'] == 1
    obj = records[0]; obj['path'] = '/private'
    with pytest.raises(ValueError):
        instrument.parse_trace(runtime.PREFIX+json.dumps(obj))
    obj.pop('path'); obj['summary']['valid'] = None
    with pytest.raises(ValueError):
        instrument.parse_trace(runtime.PREFIX+json.dumps(obj))


def test_instrumentation_rejects_unexpected_digests_and_anchors(monkeypatch):
    with pytest.raises(ScaffoldError):
        instrument.instrument_commands('invalid')
    monkeypatch.setattr(instrument, 'COMMANDS', hashlib.sha256(b'invalid').hexdigest())
    with pytest.raises(ScaffoldError, match='anchor'):
        instrument.instrument_commands('invalid')
    with pytest.raises(ScaffoldError):
        instrument.instrument_stage('invalid')


def test_trace_scope_and_pack_notice_budget(monkeypatch, capsys):
    monkeypatch.setattr(runtime, 'raster_summary', lambda _: runtime.scan(Raster()))
    runtime.trace_raster('tiles_vrt', '/private', 'mesh_dsm')
    runtime.trace_raster('after_crop', '/private', 'dsm')
    records = instrument.parse_trace(capsys.readouterr().out)
    assert [r['scope'] for r in records] == ['mesh_dsm', 'dsm']
    chunks = instrument.pack_traces('repeat_1', records, limit=350)
    assert len(chunks) == 2
    assert all(len(c.encode()) <= 350 for c in chunks)
    with pytest.raises(ValueError):
        instrument.pack_traces('repeat_1', records, limit=10)
    with pytest.raises(ValueError):
        instrument.pack_traces('repeat_1', records, limit=350, max_parts=1)
    runtime.trace_raster('tiles_vrt', '/private', '/path-not-allowed')
    assert instrument.parse_trace(capsys.readouterr().out)[0]['scope'] == 'unknown'
