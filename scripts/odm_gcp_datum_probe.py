#!/usr/bin/env python3
"""Probe pinned ODM GCP CRS handling with a synthetic point; not an ODM run.

Requires an independently obtained pinned ODM source tree, pyproj, GDAL/PROJ
command-line tools, and a verified GEOID12B grid. No downloads or data uploads.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import types
import warnings
from pathlib import Path

LOCATION_SHA256 = '36fc1fb3488fcf85a221a5971e912344d2fd55aea0ec50b263ec00b72e3b6e34'
GRID_SHA256 = '954b4959720955ba781a015b8001017ce0c3c0895953991fc731594d58db4af1'


def sha(path):
    with path.open('rb') as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def probe(source, proj_data, bin_dir):
    location = source / 'opendm/location.py'
    grid = proj_data / 'us_noaa_g2012bu0.tif'
    if sha(location) != LOCATION_SHA256 or sha(grid) != GRID_SHA256:
        raise ValueError('source or geoid grid checksum mismatch')
    # Stub OSR only for observing the real source's chosen import method.
    # The later GDAL/PROJ command line calls exercise native transformations.
    class SRS:
        def ImportFromEPSG(self, value):
            self.method, self.value = 'EPSG', value
        def ImportFromProj4(self, value):
            self.method, self.value = 'PROJ4', value
        def SetAxisMappingStrategy(self, value):
            pass
    osr = types.ModuleType('osgeo.osr')
    osr.SpatialReference = SRS
    osr.OAMS_TRADITIONAL_GIS_ORDER = 0
    osgeo = types.ModuleType('osgeo'); osgeo.osr = osr
    log = types.ModuleType('opendm.log'); log.ODM_ERROR = lambda *args: None
    sys.modules['osgeo'] = osgeo; sys.modules['osgeo.osr'] = osr; sys.modules['opendm.log'] = log
    sys.path.insert(0, str(source))
    from opendm import location as odm_location
    from pyproj import __version__ as pyproj_version, proj_version_str
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        single = odm_location.proj_srs_convert(odm_location.parse_srs_header('EPSG:6346'))
        compound = odm_location.proj_srs_convert(odm_location.parse_srs_header('EPSG:6346+5703'))
        try:
            odm_location.parse_srs_header('EPSG:6346+5703(GEOID12B)')
        except (RuntimeError, ValueError):
            geoid_header_rejected = True
        else:
            geoid_header_rejected = False
    if single.method != 'EPSG' or single.value != 6346 or compound.method != 'PROJ4' or not geoid_header_rejected:
        raise ValueError('pinned source parser did not follow expected branches')
    if '+vunits=m' not in compound.value or '+geoidgrids' in compound.value:
        raise ValueError('unexpected compound PROJ4 representation')
    env = os.environ.copy()
    env.update({'PROJ_DATA': str(proj_data), 'PROJ_LIB': str(proj_data), 'PROJ_NETWORK': 'OFF'})
    def run(name, args, stdin):
        result = subprocess.run([str(bin_dir / name), *args], input=stdin, text=True,
                                capture_output=True, check=True, env=env)
        values = result.stdout.split()
        if len(values) < 3:
            raise ValueError('invalid transformation output')
        vals = tuple(float(v) for v in values[:3])
        if not all(map(math.isfinite, vals)):
            raise ValueError('nonfinite transformation')
        return vals
    # Arbitrary synthetic coordinates in the geographic area, not survey data.
    x, y, height = 322968.0, 3076010.0, 0.021
    raw = f'{x} {y} {height}\n'
    horizontal = run('gdaltransform', ['-s_srs', 'EPSG:6346', '-t_srs', 'EPSG:32617'], raw)
    downgraded = run('gdaltransform', ['-s_srs', compound.value, '-t_srs', 'EPSG:32617'], raw)
    forward = ['+proj=pipeline', '+step', '+inv', '+proj=utm', '+zone=17', '+ellps=GRS80',
               '+step', '+proj=vgridshift', '+grids=us_noaa_g2012bu0.tif', '+multiplier=1',
               '+step', '+proj=unitconvert', '+xy_in=rad', '+xy_out=deg']
    reverse = ['+proj=pipeline', '+step', '+proj=unitconvert', '+xy_in=deg', '+xy_out=rad',
               '+step', '+inv', '+proj=vgridshift', '+grids=us_noaa_g2012bu0.tif', '+multiplier=1',
               '+step', '+proj=utm', '+zone=17', '+ellps=GRS80']
    converted = run('cct', ['-d', '9', *forward], f'{x} {y} {height} 0\n')
    roundtrip = run('cct', ['-d', '9', *reverse], f'{converted[0]} {converted[1]} {converted[2]} 0\n')
    # The TIFF grid longitudes are 0..360 degrees east. Compare nearest-grid
    # sample against the interpolated shift to independently check its sign.
    nearest = float(subprocess.check_output([str(bin_dir / 'gdallocationinfo'), '-geoloc', '-valonly',
                                            str(grid), str(converted[0] % 360), str(converted[1])],
                                           text=True, env=env).strip())
    if not math.isfinite(nearest) or abs((converted[2] - height) - nearest) > .1:
        raise ValueError('geoid shift does not agree with nearest grid value')
    error = max(abs(roundtrip[i] - (x, y, height)[i]) for i in range(3))
    if abs(horizontal[2] - height) > 1e-9 or abs(downgraded[2] - height) > 1e-9:
        raise ValueError('unexpected change to horizontal-only output Z')
    if abs(converted[2] - height) < 1 or error > .001:
        raise ValueError('explicit geoid transform or roundtrip failed')
    return {'source_location_sha256': LOCATION_SHA256, 'grid_sha256': GRID_SHA256,
            'pyproj_version': pyproj_version, 'pyproj_proj_version': proj_version_str,
            'gdal_version': subprocess.check_output([str(bin_dir / 'gdaltransform'), '--version'], text=True, env=env).strip(),
            'single_epsg_import': single.method, 'compound_import': compound.method,
            'compound_proj4': compound.value, 'geoid_qualified_header_rejected': geoid_header_rejected,
            'synthetic_input': [x, y, height], 'horizontal_output_z_m': horizontal[2],
            'compound_proj4_output_z_m': downgraded[2], 'explicit_geoid_output_z_m': converted[2],
            'nearest_geoid_grid_value_m': nearest, 'explicit_roundtrip_max_error_m': error,
            'scope': 'synthetic source-level parser probe with stub OSR and native CLI transforms; not installed ODM or full pipeline'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--proj-data', type=Path, required=True)
    parser.add_argument('--bin-dir', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(probe(args.source, args.proj_data, args.bin_dir), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
