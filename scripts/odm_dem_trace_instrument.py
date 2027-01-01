"""Strict SHA-pinned instrumentation for private ODM DSM diagnostics."""
import hashlib
import json
from pathlib import Path

from common import ScaffoldError

COMMANDS = 'f4bf33e87c1dda728650e16768143b0a6ae766b66c865800b17e1803d11271c1'
STAGE = '9dbc28b37b30bdfcd4d4eab704ae2f8379c6b7be1a2104e8f23a91f4f6a1d870'
PREFIX = 'BORUSZYN_DEM_TRACE_V1 '
RASTERS = {'tiles_vrt', 'small_before_fill', 'small_after_fill', 'merged_vrt',
           'before_smoothing', 'after_smoothing', 'before_crop', 'after_crop'}


def _editor(text, expected):
    if hashlib.sha256(text.encode()).hexdigest() != expected:
        raise ScaffoldError('Unexpected ODM DEM source digest')
    def edit(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ScaffoldError('Unexpected ODM DEM trace anchor')
        text = text.replace(old, new, 1)
    return edit, lambda: text


def instrument_commands(text):
    edit, result = _editor(text, COMMANDS)
    edit('def create_dem(input_point_cloud, dem_type,', 'from odm_dem_trace_runtime import trace_raster, trace_tiles\n\ndef create_dem(input_point_cloud, dem_type,')
    edit("    # Sort tiles by decreasing radius\n", "    trace_tiles(tiles, dem_type)\n\n    # Sort tiles by decreasing radius\n")
    line = '''    run('gdalbuildvrt -input_file_list "%s" "%s" ' % (tiles_file_list, tiles_vrt_path))\n'''
    edit(line, line + "    trace_raster('tiles_vrt', tiles_vrt_path, dem_type)\n")
    line = '''        # Fill scaled\n'''
    edit(line, "        trace_raster('small_before_fill', geotiff_small_path, dem_type)\n\n" + line)
    line = '''        # Merge filled scaled DEM with unfilled DEM using bilinear interpolation\n'''
    edit(line, "        trace_raster('small_after_fill', geotiff_small_filled_path, dem_type)\n\n" + line)
    line = '''        run('gdalbuildvrt -resolution highest -r bilinear "%s" "%s" "%s"' % (merged_vrt_path, geotiff_small_filled_path, tiles_vrt_path))\n'''
    edit(line, line + "        trace_raster('merged_vrt', merged_vrt_path, dem_type)\n")
    line = '''    if apply_smoothing:\n        median_smoothing(geotiff_path, output_path, num_workers=max_workers)\n'''
    edit(line, "    trace_raster('before_smoothing', geotiff_path, dem_type)\n\n" + line)
    line = '''    if os.path.exists(tiles_vrt_path):\n'''
    edit(line, "    trace_raster('after_smoothing', output_path, dem_type)\n\n" + line)
    return result()


def instrument_stage(text):
    edit, result = _editor(text, STAGE)
    line = 'from opendm import io\n'
    edit(line, line + 'from odm_dem_trace_runtime import trace_raster\n')
    line = '''                    if args.crop > 0 or args.boundary:\n'''
    edit(line, "                    trace_raster('before_crop', dem_geotiff_path, product)\n\n" + line)
    line = '''                    if pseudo_georeference:\n'''
    edit(line, "                    trace_raster('after_crop', dem_geotiff_path, product)\n\n" + line)
    return result()


def instrument_app(app, runtime):
    app = Path(app)
    paths = (app/'opendm/dem/commands.py', app/'stages/odm_dem.py')
    if any(p.is_symlink() or not p.is_file() for p in paths):
        raise ScaffoldError('Unsafe ODM DEM source')
    outputs = (instrument_commands(paths[0].read_text()), instrument_stage(paths[1].read_text()))
    target = app/'odm_dem_trace_runtime.py'
    if target.exists() or target.is_symlink():
        raise ScaffoldError('Unexpected ODM trace module')
    # Avoid mutating any hardlinked package-cache/source files.
    for path, text in zip(paths, outputs):
        path.unlink()
        path.write_text(text)
    target.write_text(Path(runtime).read_text())


def parse_trace(text):
    """Extract only known diagnostic objects; reject malformed or path-bearing fields."""
    records = []
    for line in text.splitlines():
        if not line.startswith(PREFIX):
            continue
        try:
            obj = json.loads(line[len(PREFIX):])
        except ValueError as exc:
            raise ValueError('Malformed DEM trace') from exc
        if not isinstance(obj, dict) or obj.get('stage') not in RASTERS | {'renderdem_tiles'} or obj.get('scope') not in ('dsm','dtm','mesh_dsm','unknown'):
            raise ValueError('Unexpected DEM trace stage')
        if obj.get('error') is True and set(obj) == {'stage', 'scope', 'error'}:
            records.append(obj)
            continue
        stage = obj['stage']
        if stage == 'renderdem_tiles':
            if set(obj) != {'stage', 'scope', 'groups'} or not isinstance(obj['groups'], list):
                raise ValueError('Unexpected DEM tile trace')
            allowed = {'radius', 'tiles', 'valid', 'masked', 'nonfinite', 'minimum', 'maximum', 'skipped_tiles'}
            for group in obj['groups']:
                if (not isinstance(group, dict) or set(group) != allowed or not _numeric(group['radius']) or group['radius'] is None or group['radius'] < 0 or
                        any(type(group[k]) is not int or group[k] < 0 for k in ('tiles','valid','masked','nonfinite','skipped_tiles')) or
                        any(not _numeric(group[k]) for k in ('minimum','maximum'))):
                    raise ValueError('Invalid DEM tile aggregate')
        else:
            if set(obj) != {'stage', 'scope', 'summary'} or not isinstance(obj['summary'], dict):
                raise ValueError('Unexpected DEM raster trace')
            summary = obj['summary']
            if summary.get('scan_skipped') is True:
                if set(summary) != {'dimensions', 'scan_skipped'}:
                    raise ValueError('Unexpected skipped raster trace')
            elif summary.get('scan_skipped') is False:
                if set(summary) != {'dimensions', 'valid', 'masked', 'nonfinite', 'minimum', 'maximum', 'constant', 'scan_skipped'}:
                    raise ValueError('Unexpected raster fields')
                if (any(type(summary[k]) is not int or summary[k] < 0 for k in ('valid','masked','nonfinite')) or
                        not all(_numeric(summary[k]) for k in ('minimum','maximum')) or
                        (summary['constant'] is not None and type(summary['constant']) is not bool)):
                    raise ValueError('Invalid raster aggregate')
            else:
                raise ValueError('Invalid raster scan state')
            if not isinstance(summary['dimensions'], list) or len(summary['dimensions']) != 2 or any(type(x) is not int or x <= 0 for x in summary['dimensions']):
                raise ValueError('Invalid raster dimensions')
        records.append(obj)
    return records


def _numeric(value):
    import math
    return value is None or (type(value) in (int, float) and math.isfinite(value))


def pack_traces(case, records, limit=2800, max_parts=4):
    """Pack fixed-vocabulary traces for the per-step Actions notice budget."""
    if case not in ('repeat_1', 'repeat_2') or not records:
        raise ValueError('Invalid trace case or empty trace')
    chunks = []
    current = []
    def encode(items):
        return json.dumps({'case': case, 'traces': items}, sort_keys=True, separators=(',', ':'))
    for record in records:
        # Revalidate to avoid accepting raw paths or arbitrary user text.
        parsed = parse_trace(PREFIX + json.dumps(record))
        if len(parsed) != 1:
            raise ValueError('Invalid trace record')
        if len(encode(current + [record]).encode()) > limit:
            if not current:
                raise ValueError('Single trace exceeds notice budget')
            chunks.append(encode(current)); current = []
        current.append(record)
    if current:
        chunks.append(encode(current))
    if len(chunks) > max_parts:
        raise ValueError('Too many trace notices')
    return chunks
