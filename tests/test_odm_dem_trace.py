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


def test_trace_framing_survives_unterminated_native_output(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path
    scripts = Path(__file__).resolve().parents[1] / 'scripts'
    program = """import os
import odm_dem_trace_runtime as r
os.write(1, b'0...10...90...')
r.raster_summary = lambda _: {'dimensions':[1,1], 'valid':1, 'masked':0, 'nonfinite':0, 'minimum':2., 'maximum':2., 'constant':True, 'scan_skipped':False}
r.trace_raster('small_after_fill', '/private', 'dsm')
os.write(1, b'0...10...')
r.trace_tiles([], 'mesh_dsm')
"""
    env = os.environ.copy(); env['PYTHONPATH'] = str(scripts)
    result = subprocess.run([sys.executable, '-c', program], text=True, capture_output=True, env=env, check=True)
    records = instrument.parse_trace(result.stdout)
    assert [(r['stage'], r['scope']) for r in records] == [('small_after_fill', 'dsm'), ('renderdem_tiles', 'mesh_dsm')]
    assert '/private' not in result.stdout
