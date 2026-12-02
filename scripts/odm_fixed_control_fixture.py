#!/usr/bin/env python3
"""Synthetic GCP/AGL sensitivity trial on a private copy of the COPR images.

COPR GCP Z values are zero-valued and lack established vertical-survey
provenance here; they cannot validate natural zero or independent elevations.
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import statistics
import subprocess
from pathlib import Path
from odm_vertical_reconstruction_fixture import check_config, classify_log

# Move held-out points toward the center; retain six other observed controls.
CONTROLS = frozenset(('gcp03', 'gcp04', 'gcp07', 'gcp08'))
HELD_OUT = frozenset(('gcp02', 'gcp05', 'gcp06', 'gcp09'))
CATEGORIES = {'edge': frozenset(('gcp02', 'gcp09')), 'center': frozenset(('gcp05', 'gcp06'))}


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
    return lines[0].strip() + '\n' + '\n'.join(rows) + '\n', withheld


def classify_last_stage(text):
    # Report only known stage labels and whitelisted failure signatures, never raw logs.
    lower = text.lower()
    terms = [('opensfm','running opensfm stage'), ('openmvs','running openmvs stage'),
             ('odm_filterpoints','running odm_filterpoints stage'), ('odm_georeferencing','running odm_georeferencing stage'),
             ('odm_dem','running odm_dem stage'), ('odm_orthophoto','running odm_orthophoto stage')]
    found = [(lower.rfind(term), name) for name,term in terms]
    last = max(found) if found else (-1, None)
    return {'last_recognized_stage': last[1] if last[0] >= 0 else None,
            'segfault_signature': any(x in lower for x in ('segmentation fault', 'signal 11', 'sigsegv', 'exit code 139')),
            'oom_signature': any(x in lower for x in ('out of memory', 'memoryerror', 'oom-kill'))}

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
    if len(images) != 41 or len(held) != 4:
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
    cases = [(f'repeat{i}', initial, 60) for i in range(4)]
    samples, sizes, configs, raster_paths, coverage, failures = [], [], [], [], [], []
    master_hashes = None
    for name, gcp, altitude in cases:
        project = projects / name; image_dir = project / 'images'; image_dir.mkdir(parents=True)
        for image in images:
            shutil.copy2((dataset/'images' if master_hashes is None else projects/'repeat0'/'images') / image.name, image_dir / image.name)
        gcp_path = project / 'controls.txt'; gcp_path.write_text(gcp)
        log = root / (name + '.log')
        gps = [str(prefix/'bin/exiftool'), '-overwrite_original', '-n', f'-GPSLatitude={lat}', '-GPSLatitudeRef=N',
               f'-GPSLongitude={-lon}', '-GPSLongitudeRef=W', f'-GPSAltitude={altitude}', '-GPSAltitudeRef=0',
               '-ext', 'jpg', str(image_dir)]
        if master_hashes is None:
            with log.open('wb') as stream:
                subprocess.run(gps, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
        image_hashes = [hashlib.sha256((image_dir / im.name).read_bytes()).hexdigest() for im in images]
        if master_hashes is None:
            master_hashes = image_hashes
        elif image_hashes != master_hashes:
            raise ValueError('case image content differs from baseline')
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
            failure.update(classify_last_stage(log.read_text(errors='replace')))
            print('SAFE_VERTICAL_FAILURE ' + json.dumps(failure, sort_keys=True), flush=True)
            failures.append(failure)
            continue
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
        band = raster.GetRasterBand(1); mask = band.GetMaskBand(); observations = []; counts = {'outside_extent': 0, 'masked': 0, 'valid': 0, 'nonfinite': 0}
        for label in sorted(held):
            x, y = held[label]
            px, py = gdal.ApplyGeoTransform(inverse, x, y)
            col, row = math.floor(px), math.floor(py)
            if not (0 <= col < raster.RasterXSize and 0 <= row < raster.RasterYSize):
                counts['outside_extent'] += 1; observations.append(None); continue
            if not mask.ReadAsArray(col, row, 1, 1)[0, 0]:
                counts['masked'] += 1; observations.append(None); continue
            v = float(band.ReadAsArray(col, row, 1, 1)[0, 0]); counts['valid' if math.isfinite(v) else 'nonfinite'] += 1; observations.append(v if math.isfinite(v) else None)
        samples.append(observations); sizes.append([raster.RasterXSize, raster.RasterYSize]); configs.append(True)
        raster_paths.append(path); coverage.append(counts)
        print('SAFE_REPEAT_CASE '+json.dumps({'case':name,'coverage':counts,'dimensions':sizes[-1]},sort_keys=True),flush=True)
    # Bounded common-grid comparison: no extrapolation or filled nodata.
    if not raster_paths:
        return {'attempted': len(cases), 'completed_reconstructions': 0, 'failures': failures, 'coverage': coverage, 'byte_identical_image_inputs': True}

    rasters = [gdal.Open(str(path)) for path in raster_paths]
    base = rasters[0]; transform = base.GetGeoTransform(); values = []
    for iy in range(40):
        for ix in range(40):
            x, y = gdal.ApplyGeoTransform(transform, (ix+.5)*base.RasterXSize/40, (iy+.5)*base.RasterYSize/40)
            pair = []
            for raster in rasters:
                px, py = gdal.ApplyGeoTransform(gdal.InvGeoTransform(raster.GetGeoTransform()), x, y)
                col, row = math.floor(px), math.floor(py)
                band = raster.GetRasterBand(1)
                if not (0 <= col < raster.RasterXSize and 0 <= row < raster.RasterYSize) or not band.GetMaskBand().ReadAsArray(col,row,1,1)[0,0]:
                    pair.append(None); continue
                val = float(band.ReadAsArray(col,row,1,1)[0,0]); pair.append(val if math.isfinite(val) else None)
            if len(pair) > 1 and all(val is not None for val in pair): values.extend(val-pair[0] for val in pair[1:])
    jointly_covered = {category: sum(all(row[i] is not None for row in samples) for i,label in enumerate(sorted(held)) if label in labels)
                       for category,labels in CATEGORIES.items()}
    per_category = [{category: sum(row[i] is not None for i,label in enumerate(sorted(held)) if label in labels)
                     for category,labels in CATEGORIES.items()} for row in samples]
    return {'attempted': len(cases), 'completed_reconstructions': len(samples), 'failures': failures,
            'coverage': coverage, 'per_case_valid_by_category': per_category, 'heldout_joint_by_category': jointly_covered,
            'controls': len(CONTROLS), 'heldout': len(HELD_OUT), 'byte_identical_image_inputs': True,
            'grid_candidates': 1600, 'grid_joint_count': len(values)//(len(samples)-1) if len(samples)>1 else 0,
            'grid_pooled_difference_count': len(values),
            'grid_median_pooled_difference_m': statistics.median(values) if values else None,
            'grid_max_abs_pooled_difference_m': max(map(abs,values)) if values else None,
            'scope': 'separate executions; synthetic camera GPS, four fixed controls, four withheld coverage probes; no measured elevations or datum validation'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    result = run(args.prefix.resolve(), args.dataset.resolve(), args.work.resolve())
    print('FIXED_CONTROL_REPORT '+json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
