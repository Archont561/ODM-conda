#!/usr/bin/env python3
"""Synthetic GCP/AGL sensitivity trial on a private copy of the COPR images.

COPR GCP Z values are zero-valued and lack established vertical-survey
provenance here; they cannot validate natural zero or independent elevations.
"""
import argparse
import json
import math
import os
import shutil
import statistics
import subprocess
from pathlib import Path

CONTROLS = frozenset(f'gcp{i:02}' for i in range(3, 9))
HELD_OUT = frozenset(('gcp02', 'gcp09'))


def prepare_gcp(text, shift):
    lines = text.strip().splitlines()
    if not lines or '+zone=11' not in lines[0] or not math.isfinite(shift):
        raise ValueError('unexpected COPR GCP header or shift')
    rows, withheld, labels = [], {}, set()
    for line in lines[1:]:
        fields = line.split()
        if len(fields) < 7:
            raise ValueError('invalid GCP observation')
        label = fields[6]
        try:
            x, y, z, px, py = (float(f) for f in fields[:5])
        except ValueError as exc:
            raise ValueError('invalid GCP coordinate') from exc
        if not all(math.isfinite(v) for v in (x, y, z, px, py)) or z != 0:
            raise ValueError('expected finite observations and zero-valued source heights')
        if label in HELD_OUT:
            xy = (x, y)
            if label in withheld and withheld[label] != xy:
                raise ValueError('inconsistent withheld target position')
            withheld[label] = xy
        elif label in CONTROLS:
            labels.add(label)
            fields[2] = str(shift)
            rows.append(' '.join(fields))
    if labels != CONTROLS or set(withheld) != HELD_OUT:
        raise ValueError('missing control or withheld labels')
    return lines[0].strip() + '\n' + '\n'.join(rows) + '\n', list(withheld.values())


def compare_samples(baseline, shifted, altitude, expected_shift, minimum=2):
    if len(baseline) != len(shifted) or len(baseline) != len(altitude):
        raise ValueError('mismatched sample lengths')
    paired = [(a, b, c) for a, b, c in zip(baseline, shifted, altitude)
              if a is not None and b is not None and c is not None
              and all(math.isfinite(v) for v in (a, b, c))]
    if len(paired) < minimum:
        raise ValueError('insufficient jointly covered sample locations')
    if not paired:
        return {'joint_sample_count': 0, 'gcp_shift_expected_m': expected_shift,
                'gcp_shift_median_m': None, 'gcp_shift_max_abs_error_m': None,
                'camera_altitude_change_m': 60, 'camera_altitude_median_dsm_change_m': None,
                'camera_altitude_max_abs_dsm_change_m': None}
    differences = [b - a for a, b, _ in paired]
    altitude_diffs = [c - a for a, _, c in paired]
    return {'joint_sample_count': len(paired), 'gcp_shift_expected_m': expected_shift,
            'gcp_shift_median_m': statistics.median(differences),
            'gcp_shift_max_abs_error_m': max(abs(d - expected_shift) for d in differences),
            'camera_altitude_change_m': 60,
            'camera_altitude_median_dsm_change_m': statistics.median(altitude_diffs),
            'camera_altitude_max_abs_dsm_change_m': max(abs(d) for d in altitude_diffs)}





def compare_with_repeat(baseline, shifted, altitude, repeat, expected_shift, minimum=2):
    if not (len(baseline) == len(shifted) == len(altitude) == len(repeat)):
        raise ValueError('mismatched sample lengths')
    mask = [all(v is not None and math.isfinite(v) for v in row)
            for row in zip(baseline, shifted, altitude, repeat)]
    common = [[value for value, keep in zip(values, mask) if keep]
              for values in (baseline, shifted, altitude, repeat)]
    result = compare_samples(*common[:3], expected_shift=expected_shift, minimum=minimum)
    delta = [b - a for a, b in zip(common[0], common[3])]
    result['baseline_repeat_median_dsm_change_m'] = statistics.median(delta) if delta else None
    result['baseline_repeat_max_abs_dsm_change_m'] = max(map(abs, delta)) if delta else None
    return result

def check_config(text):
    import yaml
    config = yaml.safe_load(text)
    if not isinstance(config, dict):
        raise ValueError('unexpected GCP/GPS/altitude configuration')
    flags = {'bundle_use_gcp': config.get('bundle_use_gcp'),
             'bundle_use_gps': config.get('bundle_use_gps'),
             'use_altitude_tag': config.get('use_altitude_tag')}
    if flags != {'bundle_use_gcp': True, 'bundle_use_gps': False, 'use_altitude_tag': True}:
        print('SAFE_VERTICAL_CONFIG ' + json.dumps({key: str(value) for key, value in flags.items()}, sort_keys=True), flush=True)
        raise ValueError('unexpected GCP/GPS/altitude configuration')
    return True

def classify_log(text, case, code):
    # Never emit raw application logs: they can contain source GCP coordinates.
    lower = text.lower()
    markers = {
        'opensfm': ('opensfm',), 'dense': ('densifypointcloud', 'openmvs'),
        'dem': ('odm_dem',), 'orthophoto': ('odm_orthophoto',),
        'missing_reconstruction': ('no valid reconstruction', 'not enough images',
                                   'could not reconstruct', 'no reconstruction'),
        'gcp_issue': ('gcp file does not', 'no valid gcp', 'could not project gcp',
                      'failed to align', 'no ground control'),
        'resource_issue': ('out of memory', 'memoryerror', 'no space left', 'killed'),
        'dependency_issue': ('modulenotfounderror', 'no such file or directory',
                             'cannot open shared object', 'command not found'),
        'no_points': ('empty point cloud', 'no points', 'no dense point cloud'),
        'exception': ('traceback (most recent call last)', 'exception:', '[error]'),
    }
    return {'case': case, 'exit_code': code,
            'signals': {key: any(term in lower for term in terms) for key, terms in markers.items()}}

def run(prefix, dataset, root):
    from osgeo import gdal, osr
    from osgeo import gdal_array  # noqa: F401 - verifies installed raster bindings
    gdal.UseExceptions()
    text = (dataset / 'gcp_list.txt').read_text()
    initial, held = prepare_gcp(text, 0)
    changed, held2 = prepare_gcp(text, 10)
    if held != held2:
        raise ValueError('withheld targets changed')
    images = sorted((dataset / 'images').glob('*.jpg'))
    if len(images) != 41 or len(held) != 2:
        raise ValueError('unexpected pinned dataset contents')
    src = osr.SpatialReference(); src.ImportFromEPSG(32611); src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst = osr.SpatialReference(); dst.ImportFromEPSG(4326); dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    # Camera geotags come only from control locations, never withheld coordinates.
    control_rows = [line.split() for line in initial.splitlines()[1:]]
    camera_x = statistics.median(float(row[0]) for row in control_rows)
    camera_y = statistics.median(float(row[1]) for row in control_rows)
    lon, lat, _ = osr.CoordinateTransformation(src, dst).TransformPoint(camera_x, camera_y, 0)
    if not (-180 < lon < 0 and 0 < lat < 90):
        raise ValueError('unexpected synthetic camera location')
    env = os.environ.copy()
    env.update({'PATH':str(prefix/'bin')+os.pathsep+os.defpath, 'PROJ_DATA':str(prefix/'share/proj'),
                'PROJ_LIB':str(prefix/'share/proj'), 'PROJ_NETWORK':'OFF', 'PYTHONNOUSERSITE':'1'})
    projects = root / 'projects'; projects.mkdir(parents=True)
    cases = [('baseline', initial, 60), ('shifted', changed, 60), ('altitude', initial, 120), ('repeat', initial, 60)]
    samples, sizes, configs, raster_paths = [], [], [], []
    for name, gcp, altitude in cases:
        project = projects / name; image_dir = project / 'images'; image_dir.mkdir(parents=True)
        for image in images:
            shutil.copy2(image, image_dir / image.name)
        gcp_path = project / 'controls.txt'; gcp_path.write_text(gcp)
        log = root / (name + '.log')
        gps = [str(prefix/'bin/exiftool'), '-overwrite_original', '-n', f'-GPSLatitude={lat}', '-GPSLatitudeRef=N',
               f'-GPSLongitude={-lon}', '-GPSLongitudeRef=W', f'-GPSAltitude={altitude}', '-GPSAltitudeRef=0',
               '-ext', 'jpg', str(image_dir)]
        with log.open('wb') as stream:
            subprocess.run(gps, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
        info = json.loads(subprocess.check_output([str(prefix/'bin/exiftool'), '-json', '-n', '-GPSAltitude',
                                                   str(image_dir/images[0].name)], env=env, text=True))
        if abs(info[0].get('GPSAltitude', -1) - altitude) > 1e-6:
            raise ValueError('failed to set synthetic camera altitude')
        cmd = [str(prefix/'bin/odm-dense-research'), '--gcp', str(gcp_path), '--dsm',
               '--pc-quality', 'lowest', '--feature-quality', 'low', '--max-concurrency', '2',
               '--matcher-neighbors', '40',
               '--skip-3dmodel', '--skip-report', '--dem-resolution', '20', '--orthophoto-resolution', '20',
               '--project-path', str(projects), name]
        with log.open('ab') as stream:
            process = subprocess.run(cmd, env=env, stdout=stream, stderr=subprocess.STDOUT, check=False)
        if process.returncode:
            failure = classify_log(log.read_text(errors='replace'), name, process.returncode)
            print('SAFE_VERTICAL_FAILURE ' + json.dumps(failure, sort_keys=True), flush=True)
            raise RuntimeError('Synthetic ODM reconstruction failed; safe diagnostic emitted')
        config = (project/'opensfm/config.yaml').read_text()
        check_config(config)
        used = (project/'odm_georeferencing/gcp_list_utm.txt').read_text().splitlines()[1:]
        used_labels = {line.split()[6] for line in used if len(line.split()) >= 7}
        if used_labels != CONTROLS or used_labels & HELD_OUT:
            raise ValueError('held-out point entered installed GCP copy or controls missing')
        path = project/'odm_dem/dsm.tif'
        raster = gdal.Open(str(path));
        if raster is None or raster.RasterCount != 1:
            raise ValueError('missing single-band DSM')
        srs = osr.SpatialReference(); srs.ImportFromWkt(raster.GetProjection())
        srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        if not srs.IsSame(src):
            raise ValueError('unexpected DSM horizontal CRS')
        inverse = gdal.InvGeoTransform(raster.GetGeoTransform())
        band = raster.GetRasterBand(1); mask = band.GetMaskBand(); observations = []
        for x, y in held:
            px, py = gdal.ApplyGeoTransform(inverse, x, y)
            col, row = math.floor(px), math.floor(py)
            if not (0 <= col < raster.RasterXSize and 0 <= row < raster.RasterYSize):
                observations.append(None); continue
            if not mask.ReadAsArray(col, row, 1, 1)[0, 0]:
                observations.append(None); continue
            v = float(band.ReadAsArray(col, row, 1, 1)[0, 0]); observations.append(v if math.isfinite(v) else None)
        samples.append(observations); sizes.append([raster.RasterXSize, raster.RasterYSize]); configs.append(True)
        raster_paths.append(path)
    covered = [sum(value is not None for value in sample) for sample in samples]
    withheld_joint = sum(all(values[i] is not None for values in samples) for i in range(len(held)))
    print('SAFE_VERTICAL_COVERAGE '+json.dumps({'heldout_valid_counts':covered,'heldout_joint_count':withheld_joint},sort_keys=True),flush=True)
    withheld_result = compare_with_repeat(*samples, expected_shift=10, minimum=0)
    # Compare bounded, nearest-neighbor samples over the baseline raster extent;
    # these are diagnostic raster positions, not independent survey points.
    rasters = [gdal.Open(str(path)) for path in raster_paths]
    if any(r is None for r in rasters):
        raise ValueError('missing reopened DSM')
    base = rasters[0]; transform = base.GetGeoTransform(); grid = []
    steps = 40
    for iy in range(steps):
        for ix in range(steps):
            grid.append(gdal.ApplyGeoTransform(transform, (ix + .5) * base.RasterXSize / steps,
                                                (iy + .5) * base.RasterYSize / steps))
    grid_samples = []
    for raster in rasters:
        inverse = gdal.InvGeoTransform(raster.GetGeoTransform())
        band = raster.GetRasterBand(1); mask = band.GetMaskBand(); values = []
        for x, y in grid:
            px, py = gdal.ApplyGeoTransform(inverse, x, y)
            col, row = math.floor(px), math.floor(py)
            if not (0 <= col < raster.RasterXSize and 0 <= row < raster.RasterYSize):
                values.append(None); continue
            if not mask.ReadAsArray(col, row, 1, 1)[0, 0]:
                values.append(None); continue
            value = float(band.ReadAsArray(col, row, 1, 1)[0, 0])
            values.append(value if math.isfinite(value) else None)
        grid_samples.append(values)
    grid_result = compare_with_repeat(*grid_samples, expected_shift=10, minimum=10)
    result = {'withheld_target_samples': withheld_result, 'withheld_valid_counts': covered,
              'shared_grid_samples': grid_result, 'grid_method': '40x40 baseline extent; nearest-neighbor sample in each DSM',
              'grid_candidates': len(grid)}
    result.update({'images_per_reconstruction':len(images), 'reconstructions':len(cases), 'controls':len(CONTROLS),
                   'withheld_targets':len(HELD_OUT), 'dsm_dimensions':sizes, 'config_checks':all(configs),
                   'camera_altitudes_synthetic_agl_m':[60,60,120,60], 'camera_horizontal_positions_synthetic':True,
                   'gcp_source_heights_all_zero':True, 'installed_research_launcher':True,
                   'scope':'synthetic GCP shift and artificial camera metadata; withheld coordinates are not independently surveyed elevations; no GEOID12B transform or measured zero'})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.prefix.resolve(), args.dataset.resolve(), args.work.resolve())
    print('VERTICAL_PIPELINE_REPORT '+json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
