"""Aggregate-only inspection of private ODM point-cloud and DEM intermediates."""
import json
import math
import subprocess
from pathlib import Path


CLOUDS = {
    'georeferenced': 'odm_georeferencing/odm_georeferenced_model.laz',
    'filtered_ply': 'odm_filterpoints/point_cloud.ply',
    'unfiltered_ply': 'odm_filterpoints/point_cloud_unfiltered.ply',
    'openmvs_ply': 'opensfm/undistorted/openmvs/scene_dense.ply',
    'openmvs_visibility_filtered_ply': 'opensfm/undistorted/openmvs/scene_dense_dense_filtered.ply',
}


def cloud_summary(summary):
    count = summary.get('num_points')
    bounds = summary.get('bounds', {})
    if type(count) is not int or count <= 0:
        raise ValueError('empty or invalid point cloud')
    spans = {}
    for axis in 'xyz':
        low, high = float(bounds['min'+axis]), float(bounds['max'+axis])
        if not math.isfinite(low) or not math.isfinite(high) or low > high:
            raise ValueError('invalid point cloud bounds')
        spans[axis] = high-low
    return {'point_count': count, 'axis_spans': spans}


def pdal_summary(summary):
    if type(summary.get('num_points')) is int and summary['num_points'] == 0:
        return {'point_count': 0, 'empty': True}
    return cloud_summary(summary)


def inspect(project, prefix, env):
    report = {'clouds': {}}
    for label, relative in CLOUDS.items():
        path = project / relative
        if not path.is_file():
            report['clouds'][label] = {'present': False}
            continue
        result = subprocess.run([str(prefix/'bin/pdal'), 'info', '--summary', str(path)],
                                env=env, text=True, capture_output=True, check=False)
        if result.returncode:
            report['clouds'][label] = {'present': True, 'pdal_read_failed': True}
            continue
        try:
            summary = pdal_summary(json.loads(result.stdout)['summary'])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            report['clouds'][label] = {'present': True, 'summary_invalid': True}
            continue
        report['clouds'][label] = {'present': True, **summary}
    raster = project/'odm_dem/dsm.tif'
    result = subprocess.run([str(prefix/'bin/gdalinfo'), '-json', '-stats', str(raster)],
                            env=env, text=True, capture_output=True, check=False)
    if result.returncode:
        report['dsm'] = {'read_failed': True}
    else:
        info = json.loads(result.stdout)
        bands = info.get('bands', [])
        if len(bands) != 1:
            raise ValueError('unexpected DSM bands')
        band = bands[0]
        minimum, maximum = band.get('minimum'), band.get('maximum')
        nodata = band.get('noDataValue')
        report['dsm'] = {'dimensions': info.get('size'), 'type': band.get('type'),
                         'minimum': minimum, 'maximum': maximum, 'nodata': nodata,
                         'minimum_equals_nodata': minimum is not None and minimum == nodata,
                         'maximum_equals_nodata': maximum is not None and maximum == nodata}
    sparse = project/'opensfm/reconstruction.json'
    if sparse.is_file():
        reconstructions = json.loads(sparse.read_text())
        report['sparse'] = {'components': len(reconstructions),
                            'shots': sum(len(r.get('shots', {})) for r in reconstructions),
                            'points': sum(len(r.get('points', {})) for r in reconstructions)}
    else:
        report['sparse'] = {'present': False}
    return report
