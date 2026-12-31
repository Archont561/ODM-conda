"""Validate DSM structure and scan all valid pixels; not positional accuracy."""
import json
import math
import sys
from pathlib import Path


def inspect(dataset, osr):
    width, height = dataset.RasterXSize, dataset.RasterYSize
    if width <= 0 or height <= 0 or dataset.RasterCount != 1:
        raise ValueError('DSM must have positive dimensions and one band')
    transform = dataset.GetGeoTransform(can_return_null=True)
    if (transform is None or len(transform) != 6 or not all(math.isfinite(x) for x in transform)
            or transform[1] * transform[5] - transform[2] * transform[4] == 0):
        raise ValueError('invalid DSM geotransform')
    srs = osr.SpatialReference()
    if not dataset.GetProjection() or srs.ImportFromWkt(dataset.GetProjection()) != 0 or not srs.IsProjected():
        raise ValueError('DSM requires a projected CRS')
    band = dataset.GetRasterBand(1)
    mask = band.GetMaskBand()
    valid = masked = nonfinite = 0
    low = high = None
    for y in range(0, height, 256):
        rows = min(256, height - y)
        values = band.ReadAsArray(0, y, width, rows)
        keep = mask.ReadAsArray(0, y, width, rows)
        if values is None or keep is None or values.shape != (rows, width) or keep.shape != values.shape:
            raise ValueError('DSM pixel read failed')
        for value, is_valid in zip(values.flat, keep.flat):
            if not is_valid:
                masked += 1
                continue
            value = float(value)
            if not math.isfinite(value):
                nonfinite += 1
                continue
            valid += 1
            low = value if low is None else min(low, value)
            high = value if high is None else max(high, value)
    if not valid or nonfinite:
        raise ValueError('DSM has no valid pixels or has unmasked nonfinite pixels')
    if low == high:
        raise ValueError('DSM is constant; no elevation variation')
    return {'dimensions': [width, height], 'bands': 1, 'projected_crs': True,
            'valid_pixels': valid, 'masked_pixels': int(masked), 'unmasked_nonfinite': nonfinite,
            'valid_fraction_of_raster': valid / (width * height),
            'coverage_scope': 'Fraction of raster rectangle; not surveyed footprint coverage or a quality threshold',
            'elevation_range': high - low,
            'scope': 'All raster pixels checked for finite unmasked values; no independent accuracy validation'}


def main():
    from osgeo import gdal, osr
    gdal.UseExceptions()
    if len(sys.argv) != 2:
        raise ValueError('Expected a DSM path')
    dataset = gdal.Open(str(Path(sys.argv[1])))
    if dataset is None:
        raise ValueError('Cannot open DSM')
    print(json.dumps(inspect(dataset, osr), sort_keys=True))


if __name__ == '__main__':
    main()
