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
import re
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


def summarize_differences(differences, mask_edges, reliefs):
    if len(differences) != len(mask_edges) or len(differences) != len(reliefs):
        raise ValueError('diagnostic sample lengths differ')
    if not differences:
        return {'count': 0, 'median_m': None, 'p95_abs_m': None, 'max_abs_m': None,
                'over_1m_count': 0, 'over_1m_near_mask_edge_count': 0, 'max_sample_baseline_relief_3x3_m': None}
    absolute = sorted(abs(x) for x in differences)
    index = math.ceil(.95 * len(absolute)) - 1
    maximum = max(range(len(differences)), key=lambda i: abs(differences[i]))
    return {'count': len(differences), 'median_m': statistics.median(differences),
            'p95_abs_m': absolute[index], 'max_abs_m': absolute[-1],
            'over_1m_count': sum(v > 1 for v in absolute),
            'over_1m_near_mask_edge_count': sum(abs(v) > 1 and edge for v, edge in zip(differences, mask_edges)),
            'max_sample_baseline_relief_3x3_m': reliefs[maximum]}


def summarize_signal_trace(text):
    # strace data remain private. Only allowlisted process names and signal counts escape.
    names = {'python', 'python3', 'DensifyPointCloud', 'InterfaceCOLMAP', 'ReconstructMesh',
             'pdal', 'gdal_translate', 'gdalwarp', 'odm-dense-research'}
    processes, signals = {}, {}
    for line in text.splitlines():
        match = re.match(r'^(\d+)\s+execve\("([^"\n]+)"', line)
        if match:
            name = Path(match.group(2)).name
            processes[match.group(1)] = name if name in names else 'other'
        match = re.match(r'^(\d+)\s+--- SIG(SEGV|BUS|ABRT)\b', line)
        if match:
            key = processes.get(match.group(1), 'unknown') + ':SIG' + match.group(2)
            signals[key] = signals.get(key, 0) + 1
    return signals


def select_shift(candidate_differences):
    """Choose shift by median absolute residual after removing median Z bias.

    All candidate arrays must be drawn from the identical fixed support.
    """
    if (0, 0) not in candidate_differences:
        raise ValueError('zero shift missing')
    lengths = {len(v) for v in candidate_differences.values()}
    if len(lengths) != 1 or not next(iter(lengths)):
        raise ValueError('candidate support must be equal and nonempty')
    def score(values):
        if not all(math.isfinite(v) for v in values):
            raise ValueError('nonfinite residual')
        bias = statistics.median(values)
        absolute = sorted(abs(v-bias) for v in values)
        return {'median_bias_m': bias, 'median_abs_centered_m': statistics.median(absolute),
                'p95_abs_centered_m': absolute[math.ceil(.95*len(absolute))-1],
                'max_abs_centered_m': absolute[-1]}
    scores = {key:score(value) for key,value in candidate_differences.items()}
    best = min(scores, key=lambda key: (scores[key]['median_abs_centered_m'], abs(key[0])+abs(key[1]), key))
    return {'sample_count': next(iter(lengths)), 'candidate_count': len(scores), 'best_shift_pixels': list(best),
            'zero_shift': scores[(0,0)], 'best_shift': scores[best]}



def spatial_partition(ix, iy):
    """Alternating 10x10 grid blocks, separated by excluded boundary rows/columns."""
    if not (0 <= ix < 40 and 0 <= iy < 40):
        raise ValueError('grid index out of range')
    if ix % 10 in (0, 9) or iy % 10 in (0, 9):
        return None
    return 'train' if (ix // 10 + iy // 10) % 2 == 0 else 'test'


def heldout_shift(train, test):
    """Fit shift and vertical bias on training blocks, evaluate both on test blocks."""
    if set(train) != set(test):
        raise ValueError('training and test candidate shifts differ')
    fitted = select_shift(train)
    if not test or len({len(values) for values in test.values()}) != 1 or not test[(0, 0)]:
        raise ValueError('test support must be equal and nonempty')
    best = tuple(fitted['best_shift_pixels'])
    def evaluate(shift, bias):
        values = test[shift]
        if not all(math.isfinite(v) for v in values):
            raise ValueError('nonfinite test residual')
        residuals = sorted(abs(v - bias) for v in values)
        return {'training_bias_m': bias, 'median_abs_residual_m': statistics.median(residuals),
                'p95_abs_residual_m': residuals[math.ceil(.95 * len(residuals)) - 1],
                'max_abs_residual_m': residuals[-1], 'over_1m_count': sum(v > 1 for v in residuals)}
    return {'train_count': fitted['sample_count'], 'test_count': len(test[(0, 0)]),
            'candidate_count': fitted['candidate_count'], 'selected_shift_pixels': list(best),
            'test_zero_shift': evaluate((0, 0), fitted['zero_shift']['median_bias_m']),
            'test_selected_shift': evaluate(best, fitted['best_shift']['median_bias_m'])}


def registration_probe(base, repeat, gdal):
    """Bounded nearest-neighbor diagnostic; outputs aggregate metrics, no coordinates."""
    shifts = [(dx,dy) for dx in range(-2,3) for dy in range(-2,3)]
    candidates = {shift: [] for shift in shifts}
    partitions = {name: {shift: [] for shift in shifts} for name in ('train', 'test')}
    base_band=base.GetRasterBand(1); other_band=repeat.GetRasterBand(1)
    bt=base.GetGeoTransform(); rt=repeat.GetGeoTransform(); invb=gdal.InvGeoTransform(bt); invr=gdal.InvGeoTransform(rt)
    if any(abs(bt[i]-expected) > 1e-5 for i,expected in ((1,.2),(2,0),(4,0),(5,-.2))):
        raise ValueError('unexpected baseline raster resolution or rotation')
    def sample(raster,band,inv,x,y):
        px,py=gdal.ApplyGeoTransform(inv,x,y); col,row=math.floor(px),math.floor(py)
        if not (0 <= col < raster.RasterXSize and 0 <= row < raster.RasterYSize): return None
        if not band.GetMaskBand().ReadAsArray(col,row,1,1)[0,0]:return None
        value=float(band.ReadAsArray(col,row,1,1)[0,0])
        return value if math.isfinite(value) else None
    maximum = None
    for iy in range(40):
        for ix in range(40):
            x,y=gdal.ApplyGeoTransform(bt,(ix+.5)*base.RasterXSize/40,(iy+.5)*base.RasterYSize/40)
            z=sample(base,base_band,invb,x,y)
            if z is None: continue
            values={shift:sample(repeat,other_band,invr,x+shift[0]*.2,y+shift[1]*.2) for shift in shifts}
            # Strict same support: a missing pixel for any candidate excludes the point.
            if any(v is None for v in values.values()): continue
            partition = spatial_partition(ix, iy)
            for shift,value in values.items():
                candidates[shift].append(value-z)
                if partition is not None:
                    partitions[partition][shift].append(value-z)
            if maximum is None or abs(values[(0,0)]-z)>maximum[0]:maximum=(abs(values[(0,0)]-z),x,y)
    if not candidates[(0,0)]:
        return {'sample_count':0,'candidate_count':len(shifts),'warning':'no common support'}
    result=select_shift(candidates)
    if partitions['train'][(0, 0)] and partitions['test'][(0, 0)]:
        result['spatial_holdout'] = heldout_shift(partitions['train'], partitions['test'])
    else:
        result['spatial_holdout'] = {'warning': 'empty train or test support'}
    if maximum:
        _,x,y=maximum
        def neighborhood(raster,band,inv):
            px,py=gdal.ApplyGeoTransform(inv,x,y); col,row=math.floor(px),math.floor(py)
            vals=[];missing=0
            for dy in range(-3,4):
                for dx in range(-3,4):
                    c,r=col+dx,row+dy
                    if not (0 <= c < raster.RasterXSize and 0 <= r < raster.RasterYSize) or not band.GetMaskBand().ReadAsArray(c,r,1,1)[0,0]:
                        missing+=1; continue
                    value=float(band.ReadAsArray(c,r,1,1)[0,0])
                    if math.isfinite(value):vals.append(value)
                    else:missing+=1
            return {'valid':len(vals),'missing':missing,'range_m':max(vals)-min(vals) if vals else None}
        result['zero_shift_max_sample_neighborhood']={'baseline':neighborhood(base,base_band,invb),
                                                       'repeat':neighborhood(repeat,other_band,invr)}
    return result

def run(prefix, dataset, root, repeats=4):
    if type(repeats) is not int or not 1 <= repeats <= 4:
        raise ValueError('repeats must be an integer between 1 and 4')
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
    cases = [(f'repeat{i}', initial, 60) for i in range(repeats)]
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
        trace = root / (name + '.trace')
        tracer = shutil.which('strace')
        traced_cmd = ([tracer, '-f', '-qq', '-e', 'trace=execve', '-e', 'signal=SIGSEGV,SIGBUS,SIGABRT',
                       '-o', str(trace), '--', *cmd] if tracer else cmd)
        with log.open('ab') as stream:
            process = subprocess.run(traced_cmd, env=env, stdout=stream, stderr=subprocess.STDOUT, check=False)
        if process.returncode:
            failure = classify_log(log.read_text(errors='replace'), name, process.returncode)
            failure.update(classify_last_stage(log.read_text(errors='replace')))
            failure['signal_trace_available'] = bool(tracer and trace.is_file())
            failure['signal_counts'] = summarize_signal_trace(trace.read_text(errors='replace')) if trace.is_file() else {}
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
    per_run_values = [[] for _ in rasters[1:]]; per_run_edges = [[] for _ in rasters[1:]]; per_run_reliefs = [[] for _ in rasters[1:]]
    pixels = [list(r.GetGeoTransform()[1:3]) + list(r.GetGeoTransform()[4:6]) for r in rasters]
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
            if len(pair) > 1 and all(val is not None for val in pair):
                differences = [val-pair[0] for val in pair[1:]]; values.extend(differences)
                # Baseline 3x3 local relief and mask-edge diagnostics, no coordinates emitted.
                bcol, brow = map(math.floor, gdal.ApplyGeoTransform(gdal.InvGeoTransform(base.GetGeoTransform()), x, y))
                band = base.GetRasterBand(1); neighbours = []; mask_edge = False
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        c, r = bcol+dx, brow+dy
                        if not (0 <= c < base.RasterXSize and 0 <= r < base.RasterYSize) or not band.GetMaskBand().ReadAsArray(c,r,1,1)[0,0]:
                            mask_edge = True; continue
                        v = float(band.ReadAsArray(c,r,1,1)[0,0])
                        if math.isfinite(v): neighbours.append(v)
                        else: mask_edge = True
                relief = max(neighbours)-min(neighbours) if neighbours else None
                for i, value in enumerate(differences):
                    per_run_values[i].append(value); per_run_edges[i].append(mask_edge); per_run_reliefs[i].append(relief)
    jointly_covered = {category: sum(all(row[i] is not None for row in samples) for i,label in enumerate(sorted(held)) if label in labels)
                       for category,labels in CATEGORIES.items()}
    per_category = [{category: sum(row[i] is not None for i,label in enumerate(sorted(held)) if label in labels)
                     for category,labels in CATEGORIES.items()} for row in samples]
    return {'attempted': len(cases), 'completed_reconstructions': len(samples), 'failures': failures,
            'coverage': coverage, 'per_case_valid_by_category': per_category, 'heldout_joint_by_category': jointly_covered,
            'controls': len(CONTROLS), 'heldout': len(HELD_OUT), 'byte_identical_image_inputs': True,
            'grid_candidates': 1600, 'grid_joint_count': len(values)//(len(samples)-1) if len(samples)>1 else 0,
            'grid_pooled_difference_count': len(values),
            'pixel_transform_terms': pixels,
            'per_run_grid_differences': [summarize_differences(v,e,r) for v,e,r in zip(per_run_values, per_run_edges, per_run_reliefs)],
            'registration_probes': [registration_probe(base, raster, gdal) for raster in rasters[1:]],
            'signal_tracing_enabled': bool(shutil.which('strace')),
            'grid_median_pooled_difference_m': statistics.median(values) if values else None,
            'grid_max_abs_pooled_difference_m': max(map(abs,values)) if values else None,
            'scope': 'separate executions; synthetic camera GPS, four fixed controls, four withheld coverage probes; no measured elevations or datum validation'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--repeats', type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    result = run(args.prefix.resolve(), args.dataset.resolve(), args.work.resolve(), args.repeats)
    # Keep each sanitized pair below hosted annotation size limits. A wrapper
    # must explicitly forward these lines, rather than only the combined report.
    for index, probe in enumerate(result['registration_probes'], 1):
        print('SAFE_REGISTRATION_PAIR '+json.dumps({'repeat_index': index, 'probe': probe}, sort_keys=True))
    print('REGISTRATION_DIAGNOSTIC_REPORT '+json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
