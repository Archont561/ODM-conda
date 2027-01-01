"""Reproducible synthetic sparse-DEM experiment; no private project data.

Run with paths to GDAL's shared library, GDAL's bin directory, and a
SHA-verified FastRasterFilter build. Intermediate rasters are temporary.
"""
import argparse
import ctypes as C
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

W, H, NODATA = 59, 65, -9999.0


def library(path):
    g = C.CDLL(str(path))
    def decl(name, result, args):
        f = getattr(g, name); f.restype = result; f.argtypes = args
        return f
    p, i, d, s = C.c_void_p, C.c_int, C.c_double, C.c_char_p
    decl('GDALAllRegister', None, [])()
    decl('GDALGetDriverByName', p, [s]); decl('GDALCreate', p, [p,s,i,i,i,i,p])
    decl('GDALOpen', p, [s,i]); decl('GDALClose', None, [p]); decl('GDALGetRasterBand', p, [p,i])
    decl('GDALGetRasterXSize', i, [p]); decl('GDALGetRasterYSize', i, [p])
    decl('GDALSetGeoTransform', i, [p,C.POINTER(d)]); decl('GDALSetRasterNoDataValue', i, [p,d])
    decl('GDALRasterIO', i, [p,i,i,i,i,i,p,i,i,i,i,i])
    return g


def create(g, path, values):
    ds = g.GDALCreate(g.GDALGetDriverByName(b'GTiff'), os.fsencode(path), W, H, 1, 6, None)
    if not ds: raise RuntimeError('GDAL create failed')
    geo = (C.c_double * 6)(0, 1, 0, H, 0, -1)
    if g.GDALSetGeoTransform(ds, geo): raise RuntimeError('GDAL geotransform failed')
    band = g.GDALGetRasterBand(ds, 1)
    if g.GDALSetRasterNoDataValue(band, NODATA): raise RuntimeError('GDAL nodata failed')
    data = (C.c_float * len(values))(*values)
    if g.GDALRasterIO(band, 1, 0, 0, W, H, data, W, H, 6, 0, 0): raise RuntimeError('GDAL write failed')
    g.GDALClose(ds)


def read(g, path):
    ds = g.GDALOpen(os.fsencode(path), 0)
    if not ds: raise RuntimeError('GDAL open failed')
    w, h = g.GDALGetRasterXSize(ds), g.GDALGetRasterYSize(ds)
    data = (C.c_float * (w*h))()
    if g.GDALRasterIO(g.GDALGetRasterBand(ds, 1), 0, 0, 0, w, h, data, w, h, 6, 0, 0): raise RuntimeError('GDAL read failed')
    g.GDALClose(ds)
    valid = [v for v in data if v != NODATA and math.isfinite(v)]
    return {'dimensions':[w,h], 'valid':len(valid), 'minimum':min(valid) if valid else None,
            'maximum':max(valid) if valid else None, 'constant':len(set(valid)) == 1 if valid else None,
            'different_from_seed':sum(abs(v - 10.0) > 1e-6 for v in valid)}


def fixture(mode):
    # GDAL's nearest-neighbour 10% sample positions for this fixed grid.
    sampled = {(int((x+.5)*W/5), int((y+.5)*H/6)) for y in range(6) for x in range(5)}
    anchor = (int(2.5*W/5), int(3.5*H/6))
    positions = [anchor]
    if mode == 'two_anchors': positions.append((int(.5*W/5), int(.5*H/6)))
    if mode == 'clustered':
        candidates = [(x,y) for y in range(20,30) for x in range(20,30)]
    else:
        candidates = [(x,y) for y in range(2,H-2,4) for x in range(2,W-2,4)]
    for point in candidates:
        if len(positions) == 46: break
        if point not in sampled and point not in positions: positions.append(point)
    assert len(positions) == 46
    values = [NODATA] * (W*H)
    for index, (x,y) in enumerate(positions): values[y*W+x] = 10 if index == 0 else 20 + index
    return values


def experiment(gdal_library, bin_dir, filter_exe):
    g = library(gdal_library)
    env = os.environ.copy(); env['PATH'] = str(bin_dir) + os.pathsep + env.get('PATH', '')
    env['OMP_NUM_THREADS'] = '1'
    def run(args): subprocess.run([str(x) for x in args], check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    results = {}
    with tempfile.TemporaryDirectory(prefix='synthetic-sparse-dem-') as temp:
        d = Path(temp)
        for mode in ('isolated', 'clustered', 'two_anchors'):
            original, small, filled, vrt, merged, filtered = [d/(mode+'-'+name) for name in ('tiles.tif','small.tif','filled.tif','merged.vrt','merged.tif','filtered.tif')]
            create(g, original, fixture(mode))
            run([bin_dir/'gdal_translate','-outsize','10%','0',original,small])
            run([bin_dir/'gdal','raster','fill-nodata','--quiet',small,filled])
            run([bin_dir/'gdalbuildvrt','-resolution','highest','-r','bilinear',vrt,filled,original])
            run([bin_dir/'gdal_translate',vrt,merged])
            run([filter_exe,merged,'--output',filtered,'--window-size','512','--radius','4'])
            results[mode] = {label:read(g,path) for label,path in [('original',original),('small',small),('filled',filled),('merged',merged),('filtered',filtered)]}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gdal-library',type=Path,required=True)
    parser.add_argument('--gdal-bin',type=Path,required=True)
    parser.add_argument('--filter',type=Path,required=True)
    args = parser.parse_args()
    print(json.dumps(experiment(args.gdal_library.resolve(), args.gdal_bin.resolve(), args.filter.resolve()), indent=2, sort_keys=True))


if __name__ == '__main__': main()
