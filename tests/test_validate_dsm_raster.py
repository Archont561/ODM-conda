"""Synthetic structural and pixel tests for DSM validation."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_dsm_raster import inspect


class SRS:
    def ImportFromWkt(self, value):
        return 0

    def IsProjected(self):
        return True


class OSR:
    SpatialReference = SRS


class Array:
    def __init__(self, rows):
        self.rows = rows
        self.shape = (len(rows), len(rows[0]))
        self.flat = [value for row in rows for value in row]


class Band:
    def __init__(self, values, mask):
        self.values, self.mask = values, mask

    def GetMaskBand(self):
        return Band(self.mask, self.mask)

    def ReadAsArray(self, x, y, width, height):
        return Array([row[x:x+width] for row in self.values[y:y+height]])


class Raster:
    RasterXSize, RasterYSize, RasterCount = 2, 2, 1

    def __init__(self, values, mask):
        self.band = Band(values, mask)

    def GetGeoTransform(self, can_return_null=False):
        return (0, 1, 0, 0, 0, -1)

    def GetProjection(self):
        return 'projected WKT'

    def GetRasterBand(self, index):
        return self.band


def test_dsm_mask_and_finite_scan():
    result = inspect(Raster([[2., 5.], [float('nan'), 3.]], [[1, 1], [0, 1]]), OSR)
    assert (result['valid_pixels'], result['masked_pixels'], result['elevation_range']) == (3, 1, 3.)
    assert result['valid_fraction_of_raster'] == .75
    assert 'not surveyed footprint' in result['coverage_scope']


def test_dsm_rejects_unmasked_nonfinite_and_empty():
    with pytest.raises(ValueError):
        inspect(Raster([[2., float('nan')], [3., 4.]], [[1, 1], [1, 1]]), OSR)
    with pytest.raises(ValueError):
        inspect(Raster([[2., 3.], [3., 4.]], [[0, 0], [0, 0]]), OSR)


def test_dsm_rejects_constant_surface():
    with pytest.raises(ValueError, match='constant'):
        inspect(Raster([[7., 7.], [7., 7.]], [[1, 1], [1, 1]]), OSR)
