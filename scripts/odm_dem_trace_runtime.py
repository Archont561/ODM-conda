"""Diagnostic-only in-process DSM probes: aggregate pixel statistics, no paths."""
import json
import math

PREFIX = 'BORUSZYN_DEM_TRACE_V1 '
MAX_PIXELS = 5000000


def scan(dataset):
    width, height = dataset.RasterXSize, dataset.RasterYSize
    if width <= 0 or height <= 0 or dataset.RasterCount != 1:
        raise ValueError('Invalid raster dimensions or band count')
    if width * height > MAX_PIXELS:
        return {'dimensions': [width, height], 'scan_skipped': True}
    band = dataset.GetRasterBand(1)
    mask = band.GetMaskBand()
    valid = masked = nonfinite = 0
    low = high = None
    for y in range(0, height, 256):
        rows = min(256, height-y)
        values = band.ReadAsArray(0, y, width, rows)
        keep = mask.ReadAsArray(0, y, width, rows)
        if values is None or keep is None or values.shape != (rows, width) or keep.shape != values.shape:
            raise ValueError('Raster read failed')
        for v, k in zip(values.flat, keep.flat):
            if not k:
                masked += 1
                continue
            v = float(v)
            if not math.isfinite(v):
                nonfinite += 1
                continue
            valid += 1
            low = v if low is None else min(low, v)
            high = v if high is None else max(high, v)
    return {'dimensions': [width, height], 'valid': valid, 'masked': masked,
            'nonfinite': nonfinite, 'minimum': low, 'maximum': high,
            'constant': low == high if low is not None else None, 'scan_skipped': False}


def raster_summary(path):
    from osgeo import gdal
    dataset = gdal.Open(str(path), gdal.GA_ReadOnly)
    if dataset is None:
        raise ValueError('Cannot open raster')
    try:
        return scan(dataset)
    finally:
        dataset = None


def trace_raster(stage, path, scope='unknown'):
    try:
        record = {'stage': stage, 'scope': safe_scope(scope), 'summary': raster_summary(path)}
    except Exception:
        record = {'stage': stage, 'scope': safe_scope(scope), 'error': True}
    # Native GDAL progress can leave stdout mid-line; start a fresh record.
    print('\n' + PREFIX + json.dumps(record, sort_keys=True, allow_nan=False), flush=True)


def safe_scope(scope):
    return scope if scope in ('dsm', 'dtm', 'mesh_dsm') else 'unknown'


def trace_tiles(tiles, scope='unknown'):
    try:
        groups = {}
        for tile in tiles:
            radius = float(tile['radius'])
            if not math.isfinite(radius) or radius < 0:
                raise ValueError('Invalid radius')
            summary = raster_summary(tile['filename'])
            group = groups.setdefault(radius, {'radius': radius, 'tiles': 0, 'valid': 0, 'masked': 0,
                                                'nonfinite': 0, 'minimum': None, 'maximum': None, 'skipped_tiles': 0})
            group['tiles'] += 1
            if summary['scan_skipped']:
                group['skipped_tiles'] += 1
                continue
            for k in ('valid', 'masked', 'nonfinite'):
                group[k] += summary[k]
            lo, hi = summary['minimum'], summary['maximum']
            if lo is not None:
                group['minimum'] = lo if group['minimum'] is None else min(group['minimum'], lo)
                group['maximum'] = hi if group['maximum'] is None else max(group['maximum'], hi)
        record = {'stage': 'renderdem_tiles', 'scope': safe_scope(scope), 'groups': [groups[k] for k in sorted(groups)]}
    except Exception:
        record = {'stage': 'renderdem_tiles', 'scope': safe_scope(scope), 'error': True}
    # Native GDAL progress can leave stdout mid-line; start a fresh record.
    print('\n' + PREFIX + json.dumps(record, sort_keys=True, allow_nan=False), flush=True)
