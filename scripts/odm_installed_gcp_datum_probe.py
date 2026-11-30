#!/usr/bin/env python3
"""Synthetic installed-package GCP/vertical datum probe, not an ODM pipeline."""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

GRID_SHA256 = '954b4959720955ba781a015b8001017ce0c3c0895953991fc731594d58db4af1'


def verify_grid(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    if h.hexdigest() != GRID_SHA256:
        raise ValueError('unexpected GEOID12B grid')


def evaluate(orthometric, ellipsoidal, compound_z, converted_z):
    for value in (orthometric, ellipsoidal, compound_z, converted_z):
        if not math.isfinite(value):
            raise ValueError('nonfinite height')
    return {'compound_z_unchanged': abs(compound_z - orthometric) < 1e-7,
            'preconverted_z_preserved': abs(converted_z - ellipsoidal) < 1e-7,
            'explicit_grid_shift_m': ellipsoidal - orthometric}


def run(prefix, app, grid):
    verify_grid(grid)
    if not (app / 'opendm/gcp.py').is_file() or not (prefix / 'share/proj/proj.db').is_file():
        raise ValueError('expected installed ODM application and PROJ data')
    sys.path.insert(0, str(app))
    import pyproj
    from osgeo import gdal
    from opendm.gcp import GCPFile
    from opendm import location
    with tempfile.TemporaryDirectory(prefix='datum-probe-') as tmp:
        tmp = Path(tmp); proj = tmp / 'proj'; proj.mkdir()
        for item in (prefix / 'share/proj').iterdir():
            if item.name != grid.name:
                (proj / item.name).symlink_to(item)
        (proj / grid.name).symlink_to(grid.resolve())
        env = os.environ.copy()
        env.update({'PROJ_DATA': str(proj), 'PROJ_LIB': str(proj), 'PROJ_NETWORK': 'OFF'})
        pipeline = ['+proj=pipeline', '+step', '+inv', '+proj=utm', '+zone=17', '+ellps=GRS80',
                    '+step', '+proj=vgridshift', '+grids=us_noaa_g2012bu0.tif', '+multiplier=1',
                    '+step', '+proj=unitconvert', '+xy_in=rad', '+xy_out=deg']
        x, y, orthometric = 322968.0, 3076010.0, 0.021  # Synthetic, not an observed survey point.
        proc = subprocess.run([str(prefix / 'bin/cct'), '-d', '9', *pipeline], input=f'{x} {y} {orthometric} 0\n',
                              text=True, capture_output=True, env=env, check=True)
        parsed = proc.stdout.split()
        if len(parsed) < 3:
            raise ValueError('unexpected cct output')
        ellipsoidal = float(parsed[2])
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            try:
                location.parse_srs_header('EPSG:6346+5703(GEOID12B)')
            except (RuntimeError, ValueError):
                geoid_header_rejected = True
            else:
                geoid_header_rejected = False
            source = location.proj_srs_convert(location.parse_srs_header('EPSG:6346+5703'))
            compound_proj4 = source.ExportToProj4()
            def convert(header, z, name):
                f = tmp / (name + '.txt'); out = tmp / (name + '-utm.txt')
                f.write_text(f'{header}\n{x} {y} {z:.9f} 10 10 synthetic.jpg c0\n')
                gcp = GCPFile(str(f))
                gcp.create_utm_copy(str(out))
                converted = GCPFile(str(out)); entries = list(converted.iter_entries())
                if len(entries) != 1:
                    raise ValueError('unexpected output GCP count')
                return converted.raw_srs, entries[0].z
            compound_header, compound_z = convert('EPSG:6346+5703', orthometric, 'compound')
            preconverted_header, converted_z = convert('EPSG:6346', ellipsoidal, 'preconverted')
        summary = evaluate(orthometric, ellipsoidal, compound_z, converted_z)
        if not geoid_header_rejected or not summary['compound_z_unchanged'] or not summary['preconverted_z_preserved'] or abs(summary['explicit_grid_shift_m']) < 1:
            raise ValueError('installed datum behavior differs from expected; investigate rather than assume')
        return {'geoid_header_rejected': geoid_header_rejected, 'compound_proj4': compound_proj4,
                'compound_output_header': compound_header, 'preconverted_output_header': preconverted_header,
                'orthometric_input_m': orthometric, 'grid_ellipsoidal_m': ellipsoidal,
                'compound_output_z_m': compound_z, 'preconverted_output_z_m': converted_z,
                'checks': summary, 'grid_sha256': GRID_SHA256, 'pyproj_version': pyproj.__version__,
                'pyproj_proj_version': pyproj.proj_version_str, 'gdal_version': gdal.VersionInfo('--version'),
                'scope': 'installed GCP parser and UTM-copy on synthetic coordinates with explicit external GEOID12B calculation; not a reconstruction, WGS84 ellipsoidal equivalence, or vertical accuracy validation'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, required=True)
    parser.add_argument('--app', type=Path, required=True)
    parser.add_argument('--grid', type=Path, required=True)
    args = parser.parse_args()
    print('INSTALLED_DATUM_REPORT ' + json.dumps(run(args.prefix.resolve(), args.app.resolve(), args.grid.resolve()), sort_keys=True))


if __name__ == '__main__':
    main()
