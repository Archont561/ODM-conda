"""Research-only synthetic support/coverage diagnostics and alternatives.

The rectangular ROI and elevation reference are synthetic, not a surveyed
footprint or terrain. These diagnostics are not production validation gates.
"""
import argparse
import ctypes as C
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

import odm_sparse_dem_experiment as base

ROI = (5, 5, 54, 60)  # x0,y0 inclusive; x1,y1 exclusive


def elevation(x, y):
    return 10 + 0.02*x + 0.03*y


def read_values(g, path):
    ds = g.GDALOpen(os.fsencode(path), 0)
    if not ds: raise RuntimeError('GDAL open failed')
    w, h = g.GDALGetRasterXSize(ds), g.GDALGetRasterYSize(ds)
    data = (C.c_float * (w*h))()
    if g.GDALRasterIO(g.GDALGetRasterBand(ds, 1), 0, 0, 0, w, h, data, w, h, 6, 0, 0):
        g.GDALClose(ds); raise RuntimeError('GDAL read failed')
    result = list(data); g.GDALClose(ds)
    return w, h, result


def metrics(values, observed, roi=ROI, support_only=False):
    x0, y0, x1, y1 = roi
    if (len(values) != base.W*base.H or len(observed) != len(values) or
            not (0 <= x0 < x1 <= base.W and 0 <= y0 < y1 <= base.H)):
        raise ValueError('Mismatched raster or invalid synthetic ROI')
    roi_count = supported = valid = supported_valid = inferred_valid = 0
    absolute_errors = []; supported_errors = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y*base.W+x; roi_count += 1
            has_support = observed[i] != base.NODATA and math.isfinite(observed[i])
            supported += int(has_support)
            is_valid = values[i] != base.NODATA and math.isfinite(values[i]) and (has_support or not support_only)
            if not is_valid: continue
            valid += 1; supported_valid += int(has_support); inferred_valid += int(not has_support)
            error = abs(values[i] - elevation(x,y)); absolute_errors.append(error)
            if has_support: supported_errors.append(error)
    def mean(xs): return sum(xs)/len(xs) if xs else None
    return {'roi_pixels':roi_count, 'observed_support_pixels':supported,
            'observed_support_fraction':supported/roi_count, 'valid_output_pixels':valid,
            'output_valid_fraction':valid/roi_count, 'supported_valid_pixels':supported_valid,
            'inferred_valid_pixels':inferred_valid, 'inferred_fraction_of_valid':inferred_valid/valid if valid else None,
            'synthetic_reference_mae_all_valid':mean(absolute_errors),
            'synthetic_reference_mae_supported_valid':mean(supported_errors)}


def experiment(gdal_library, bin_dir, filter_exe):
    g = base.library(gdal_library)
    env = os.environ.copy(); env['PATH'] = str(bin_dir)+os.pathsep+env.get('PATH',''); env['OMP_NUM_THREADS']='1'
    def run(args): subprocess.run([str(x) for x in args], check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    results = {}
    with tempfile.TemporaryDirectory(prefix='synthetic-dem-coverage-') as tmp:
        d = Path(tmp)
        for case in ('isolated','clustered','two_anchors'):
            pattern = base.fixture(case)
            observed = [elevation(i%base.W,i//base.W) if v != base.NODATA else base.NODATA for i,v in enumerate(pattern)]
            original, small, filled, vrt, merged, filtered = [d/(case+'-'+n) for n in ('input.tif','small.tif','filled.tif','merged.vrt','merged.tif','filtered.tif')]
            base.create(g,original,observed)
            run([bin_dir/'gdal_translate','-outsize','10%','0',original,small])
            run([bin_dir/'gdal','raster','fill-nodata','--quiet',small,filled])
            run([bin_dir/'gdalbuildvrt','-resolution','highest','-r','bilinear',vrt,filled,original])
            run([bin_dir/'gdal_translate',vrt,merged])
            run([filter_exe,merged,'--output',filtered,'--window-size','512','--radius','4'])
            grids = [read_values(g,path) for path in (original,merged,filtered)]
            if any((w,h) != (base.W,base.H) for w,h,_ in grids):
                raise ValueError('Synthetic grids differ in size')
            original_values, merged_values, filtered_values = [values for _,_,values in grids]
            _, _, small_values = read_values(g,small)
            results[case] = {'downsample_valid':sum(v != base.NODATA and math.isfinite(v) for v in small_values),
                'observed_only':metrics(original_values,original_values),
                'fill_no_smoothing':metrics(merged_values,original_values),
                'fill_radius4':metrics(filtered_values,original_values),
                'fill_radius4_masked_to_observed':metrics(filtered_values,original_values,support_only=True)}
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gdal-library',type=Path,required=True)
    parser.add_argument('--gdal-bin',type=Path,required=True)
    parser.add_argument('--filter',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(experiment(args.gdal_library.resolve(),args.gdal_bin.resolve(),args.filter.resolve()),indent=2,sort_keys=True))


if __name__ == '__main__': main()
